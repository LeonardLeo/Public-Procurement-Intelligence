"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const node=(tag,text)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=String(text);return x};
 const label=x=>x.replaceAll("_"," ").replaceAll("+"," / ");
 function row(id,values){
   const tr=node("tr");values.forEach((value,i)=>{const cell=node(i===0?"th":"td",value);if(i===0)cell.scope="row";tr.append(cell)});$(id).append(tr);
 }
 function render(data){
   if(data.kind!=="synthetic_lifecycle_demonstration")throw Error("Unexpected evidence");
   const d=data.lifecycle;
   $("lifecycle-stages").replaceChildren();$("lifecycle-links").replaceChildren();
   for(const [pattern,n] of Object.entries(d.stage_patterns))row("lifecycle-stages",[label(pattern),n]);
   for(const [reason,n] of Object.entries(d.contract_award_reference))row("lifecycle-links",[label(reason),n]);
   function detail(){
     const h=d.histories[$("lifecycle-kind").value];
     for(const id of ["lifecycle-status","lifecycle-transitions","lifecycle-changes"])$(id).replaceChildren();
     $("lifecycle-summary").textContent=h.distinct_keys+" distinct keys, "+h.repeated_keys+" repeated keys, "+(h.version_counts.ambiguous_groups||0)+" ambiguous timestamp groups";
     for(const [status,n] of Object.entries(h.latest_explicit_status))row("lifecycle-status",[label(status),n]);
     for(const r of h.status_pairs)row("lifecycle-transitions",[label(r.from),label(r.to),r.count]);
     if(!h.status_pairs.length)row("lifecycle-transitions",["No comparable pairs","Not available","Not available"]);
     for(const r of h.field_changes)row("lifecycle-changes",[r.field,label(r.change),r.count]);
     if(!h.field_changes.length)row("lifecycle-changes",["No comparable changes","Not available","Not available"]);
   }
   $("lifecycle-kind").onchange=detail;detail();
 }
 let loaded=false;
 $("lifecycle-toggle").addEventListener("click",async()=>{
   const button=$("lifecycle-toggle"),area=$("lifecycle-demo"),message=$("lifecycle-message");
   if(!area.hidden){area.hidden=true;button.setAttribute("aria-expanded","false");button.textContent="Inspect fictional lifecycle";message.textContent="No empirical lifecycle reconstruction is available.";return}
   button.disabled=true;
   try{
     if(!loaded){const response=await fetch("/api/lifecycle-demo");if(!response.ok)throw Error("Unavailable");render(await response.json());loaded=true}
     area.hidden=false;button.setAttribute("aria-expanded","true");button.textContent="Hide fictional lifecycle";message.textContent="Fictional example displayed; not historical findings.";
   }catch(e){message.textContent="Fictional example unavailable. No substitute evidence shown."}
   finally{button.disabled=false}
 });
})();
