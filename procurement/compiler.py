"""Strict, schema-driven OCDS core compiled releases; local use only.

Schema is supplied locally. No remote reference resolution, extensions fetched,
or claims about a particular publisher's implementation.
"""
import argparse,copy,hashlib,json,os,re
from urllib.parse import unquote
from pathlib import Path
from .core import instant,canonical,identifier
from .source import strict_json,MAX_BYTES
from .competition_export import read_local_packages

MAX_DEPTH=64
MAX_RELEASES=10000

def resolve(schema,root):
    visited=set()
    if not isinstance(schema,dict):raise ValueError("Invalid schema node")
    while "$ref" in schema:
        ref=schema["$ref"]
        if not isinstance(ref,str) or not ref.startswith("#/") or re.search(r"%(?![0-9A-Fa-f]{2})",ref):
            raise ValueError("Unsupported schema reference")
        try:ref=unquote(ref,errors="strict")
        except UnicodeError as exc:raise ValueError("Invalid schema reference encoding") from exc
        if ref in visited or re.search(r"~(?![01])",ref):raise ValueError("Invalid or cyclic schema reference")
        visited.add(ref);schema=root
        # Only reviewed schema positions, never annotations or property maps.
        parts=[segment.replace("~1","/").replace("~0","~") for segment in ref[2:].split("/")]
        try:
            while parts:
                keyword=parts.pop(0)
                if keyword in ("properties","patternProperties","definitions","dependencies"):
                    schema=schema[keyword][parts.pop(0)]
                elif keyword in ("items","additionalProperties","additionalItems","not"):
                    schema=schema[keyword]
                    if isinstance(schema,list):
                        index=parts.pop(0)
                        if not index.isdecimal() or str(int(index))!=index:raise ValueError("Invalid schema index")
                        schema=schema[int(index)]
                elif keyword in ("allOf","anyOf","oneOf"):
                    index=parts.pop(0)
                    if not index.isdecimal() or str(int(index))!=index:raise ValueError("Invalid schema index")
                    schema=schema[keyword][int(index)]
                else:raise ValueError("Reference outside schema positions")
                if not isinstance(schema,dict):raise ValueError("Invalid schema reference")
        except (KeyError,IndexError,TypeError) as exc:
            raise ValueError("Invalid schema reference") from exc
    return schema

def keyed_array(schema,root):
    item=resolve(schema.get("items",{}),root)
    typ=item.get("type")
    return not schema.get("wholeListMerge",False) and (typ=="object" or isinstance(typ,list) and "object" in typ) and "id" in item.get("properties",{})

def validate_value(value,schema,root,depth=0):
    """Validate nested fields in literal arrays without requiring complete patches."""
    if depth>MAX_DEPTH:raise ValueError("Validation depth exceeded")
    field=resolve(schema,root)
    if value is None:return
    kinds=field.get("type",[])
    kinds=[kinds] if isinstance(kinds,str) else kinds
    actual=("object" if isinstance(value,dict) else "array" if isinstance(value,list) else "boolean" if type(value) is bool else "integer" if type(value) is int else "number" if type(value) is float else "string" if isinstance(value,str) else "invalid")
    if actual=="invalid" or (kinds and actual not in kinds and not(actual=="integer" and "number" in kinds)):
        raise ValueError("Inconsistent field type")
    if isinstance(value,dict):
        for key,v in value.items():
            if key not in field.get("properties",{}):raise ValueError("Unknown schema field; extension schema required")
            validate_value(v,field["properties"][key],root,depth+1)
    elif isinstance(value,list):
        item=field.get("items",{})
        if not isinstance(item,dict):raise ValueError("Unsupported array schema")
        for v in value:validate_value(v,item,root,depth+1)

def merge(out,patch,schema,root,depth=0):
    if depth>MAX_DEPTH:raise ValueError("Merge depth exceeded")
    schema=resolve(schema,root)
    for key,value in patch.items():
        if key not in schema.get("properties",{}):raise ValueError("Unknown schema field; extension schema required")
        field=resolve(schema["properties"][key],root)
        if field.get("omitWhenMerged"):continue
        if value is None:
            out.pop(key,None);continue
        kinds=field.get("type",[])
        kinds=[kinds] if isinstance(kinds,str) else kinds
        actual=("object" if isinstance(value,dict) else "array" if isinstance(value,list) else "boolean" if type(value) is bool else "integer" if type(value) is int else "number" if type(value) is float else "string")
        if kinds and actual not in kinds and not(actual=="integer" and "number" in kinds):raise ValueError("Inconsistent field type")
        if isinstance(value,dict):
            existing=out.setdefault(key,{})
            if not isinstance(existing,dict):raise ValueError("Inconsistent object type")
            merge(existing,value,field,root,depth+1)
        elif isinstance(value,list) and keyed_array(field,root):
            if not value:continue
            item=resolve(field["items"],root)
            target=out.setdefault(key,[])
            if not isinstance(target,list):raise ValueError("Inconsistent array type")
            byid={(type(v["id"]),v["id"]):v for v in target}
            seen=set()
            for v in value:
                k=v.get("id") if isinstance(v,dict) else None
                if not (identifier(k) or type(k) is int):raise ValueError("Invalid identifier-merged object")
                ident=(type(k),k)
                if ident in seen:raise ValueError("Duplicate array identifier")
                seen.add(ident)
                if ident not in byid:
                    byid[ident]={};target.append(byid[ident])
                merge(byid[ident],v,item,root,depth+1)
        elif isinstance(value,list):
            # Whole-list replacement, including an explicitly empty array.
            validate_value(value,field,root,depth+1)
            out[key]=copy.deepcopy(value)
        else:out[key]=copy.deepcopy(value)
    return out

def ordered_history(releases,as_of,*,reviewed_equal_date_order=False):
    cutoff=instant(as_of);seen={};history=[];process=None
    if not isinstance(releases,list) or len(releases)>MAX_RELEASES:raise ValueError("Release budget exceeded")
    for r in releases:
        if not isinstance(r,dict):raise ValueError("Invalid release")
        ocid,rid=identifier(r.get("ocid")),identifier(r.get("id"))
        if not ocid or not rid or not isinstance(r.get("tag"),list) or not r["tag"] or not all(isinstance(t,str) for t in r["tag"]) or len(set(r["tag"]))!=len(r["tag"]) or "compiled" in r["tag"]:raise ValueError("Invalid release metadata")
        if process is None:process=ocid
        if process!=ocid:raise ValueError("Mixed process history")
        date=instant(r.get("date"))
        if date>cutoff:continue
        digest=canonical(r)
        if rid in seen:
            if seen[rid]!=digest:raise ValueError("Conflicting release ID")
            continue
        seen[rid]=digest;history.append((date,rid,r))
    if not history:raise ValueError("No releases by cutoff")
    # Stable time sort preserves an explicitly reviewed order only when opted in.
    history.sort(key=lambda x:x[0])
    if not reviewed_equal_date_order and len({x[0] for x in history})!=len(history):raise ValueError("Ambiguous release timestamp")
    return process,history

def _compile_history(process,history,schema):
    state={}
    for _,_,r in history:merge(state,r,schema,schema)
    latest=history[-1][2]
    state.update(id=process+"-"+latest["date"],date=latest["date"],tag=["compiled"])
    return state

def compile_process(releases,schema,as_of,*,reviewed_equal_date_order=False):
    process,history=ordered_history(releases,as_of,reviewed_equal_date_order=reviewed_equal_date_order)
    return _compile_history(process,history,schema)

def version_merge(out,patch,schema,root,release,array_entry=False,top=False):
    schema=resolve(schema,root)
    for key,value in patch.items():
        field=resolve(schema["properties"][key],root)
        if field.get("omitWhenMerged"):continue
        if (top and key=="ocid") or (array_entry and key=="id"):
            out[key]=value;continue
        # Literal null is representable for scalar/whole-list fields. A whole
        # object or keyed-list null has no safe representation in this profile.
        types=field.get("type",[])
        types=[types] if isinstance(types,str) else types
        if value is None and ("object" in types or ("array" in types and keyed_array(field,root))):
            raise ValueError("Whole structured null unsupported in versioned profile")
        if isinstance(value,dict):
            if value:version_merge(out.setdefault(key,{}),value,field,root,release)
        elif isinstance(value,list) and keyed_array(field,root):
            if not value:continue
            item=resolve(field["items"],root);target=out.setdefault(key,[])
            index={(type(v["id"]),v["id"]):v for v in target}
            for v in value:
                ident=(type(v["id"]),v["id"])
                if ident not in index:index[ident]={"id":v["id"]};target.append(index[ident])
                version_merge(index[ident],v,item,root,release,array_entry=True)
        else:
            values=out.setdefault(key,[])
            if not values or canonical(values[-1]["value"])!=canonical(value):
                values.append({"releaseID":release["id"],"releaseDate":release["date"],"releaseTag":copy.deepcopy(release["tag"]),"value":copy.deepcopy(value)})
    return out

def _version_history(history,schema):
    state={}
    for _,_,r in history:version_merge(state,r,schema,schema,r,top=True)
    return state

def version_process(releases,schema,as_of,*,reviewed_equal_date_order=False):
    # A successful strict compiled pass is the precondition for versioning.
    process,history=ordered_history(releases,as_of,reviewed_equal_date_order=reviewed_equal_date_order)
    _compile_history(process,history,schema)
    return _version_history(history,schema)

def compile_packages(packages,schema,as_of,versioned=False):
    cutoff=instant(as_of)
    grouped={};n=0
    for p in packages:
        if p.get("version")!="1.1" or p.get("extensions"):raise ValueError("Core OCDS 1.1 packages only; declared extensions unsupported")
        for r in p["releases"]:
            if not isinstance(r,dict) or not identifier(r.get("ocid")):raise ValueError("Invalid process")
            n+=1
            if n>MAX_RELEASES:raise ValueError("Release budget exceeded")
            if instant(r.get("date"))<=cutoff:grouped.setdefault(r["ocid"],[]).append(r)
    records=[]
    for k,v in sorted(grouped.items()):
        process,history=ordered_history(v,as_of)
        record={"ocid":k,"compiledRelease":_compile_history(process,history,schema)}
        if versioned:record["versionedRelease"]=_version_history(history,schema)
        records.append(record)
    return records

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schema",required=True,type=Path);p.add_argument("--as-of",required=True)
    p.add_argument("--validate-output",action="store_true",help="Validate compiled records with local Draft 4 schema (requires jsonschema)");p.add_argument("--versioned",action="store_true");p.add_argument("--output",required=True,type=Path);p.add_argument("packages",nargs="+",type=Path)
    a=p.parse_args()
    try:
        root=Path("runs").resolve();out=a.output.resolve()
        if root not in out.parents:raise ValueError("Private output must be inside runs")
        if not a.schema.is_file():raise ValueError("Schema must be local regular file")
        with a.schema.open("rb") as f:raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError("Schema too large")
        schema=strict_json(raw);packages,manifest=read_local_packages(a.packages)
        records=compile_packages(packages,schema,a.as_of,versioned=a.versioned)
        if a.validate_output:
            from .schema_validation import validate_compiled
            for record in records:validate_compiled(record["compiledRelease"],schema)
        result={"schema_sha256":hashlib.sha256(raw).hexdigest(),"schema_validation":"compiled_records_checked" if a.validate_output else "not_requested","kind":"local_unverified_core_compilation","as_of":a.as_of,"inputs":manifest,"records":records}
        data=json.dumps(result,allow_nan=False,indent=2)
        if len(data.encode())>128*1024*1024:raise ValueError("Output budget exceeded")
        out.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(data)
    except (OSError,ValueError,TypeError,KeyError,RecursionError,OverflowError,ImportError):
        p.exit(2,"Compilation rejected: incompatible schema, release history or output.\n")
    print(json.dumps({"records_compiled":len(records),"private_output_written":True}))
if __name__=="__main__":main()
