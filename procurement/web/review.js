"use strict";
const $=id=>document.getElementById(id),el=(t,v)=>{const x=document.createElement(t);if(v!==undefined)x.textContent=v;return x};
const labels={buyer_identifier_unresolved:"Buyer identifier unresolved",single_supplier_identifier_unresolved:"Single supplier identifier unresolved",multiple_supplier_entries:"Multiple supplier entries",missing_or_empty_supplier_list:"Missing or empty supplier list"};
let data,filtered=[],page=0,chosen=null;const pageSize=20;
function metric(label,value){const x=el("div");x.className="metric";x.append(el("small",label),el("strong",String(value)));$("counts").append(x)}
function kv(label,value){const x=el("div");x.append(el("dt",label),el("dd",String(value)));$("award").append(x)}
function inspect(i){chosen=i;const a=data.observations[i];$("selection-announcement").textContent="Selected award "+a.award_id;$("empty").hidden=true;$("detail").hidden=false;for(const id of ["award","flags","history"])$(id).replaceChildren();
 for(const [k,v] of [["Process",a.ocid],["Award",a.award_id],["Supporting release",a.release_id],["Release date",a.release_date],["Published value",a.currency+" "+a.amount],["Supplier allocated",a.supplier_allocated?"Yes":"No"],["Release SHA-256",a.release_sha256]])kv(k,v);
 if(!a.review_reasons.length)$("flags").append(el("p","No flagged attribution gaps under these rules."));
 for(const k of a.review_reasons){const x=el("p",labels[k]);x.className="flag";$("flags").append(x)}
 for(const r of data.histories[a.ocid]){const x=el("div");x.className="history-row"+(r.release_id===a.release_id?" support":"");x.append(el("strong",r.date+(r.release_id===a.release_id?" · Supporting release":"")),el("small",r.release_id),el("small",r.tags.join(" / ")||"No recognised tags"));const h=el("div",r.sha256);h.className="hash";x.append(h);$("history").append(x)}
 for(const b of document.querySelectorAll(".queue-entry"))b.setAttribute("aria-pressed",String(Number(b.dataset.index)===i));
}
function draw(){const start=page*pageSize,rows=filtered.slice(start,start+pageSize);$("queue").replaceChildren();$("result-count").textContent=filtered.length+" matching observations";$("page").textContent=(filtered.length?page+1:0)+" / "+Math.ceil(filtered.length/pageSize);$("prev").disabled=page===0;$("next").disabled=start+pageSize>=filtered.length;
 for(const i of rows){const a=data.observations[i],b=el("button");b.className="queue-entry";b.dataset.index=i;b.setAttribute("aria-pressed",String(i===chosen));b.append(el("strong",a.award_id),el("small",a.currency+" "+a.amount+" · "+a.review_reasons.length+" gaps"),el("small",a.ocid));b.onclick=()=>inspect(i);$("queue").append(b)}
 if(!filtered.includes(chosen)){chosen=null;$("selection-announcement").textContent="No award selected";$("detail").hidden=true;$("empty").hidden=false}
}
function filter(){const q=$("query").value.toLowerCase(),r=$("reason").value,c=$("currency").value;filtered=data.observations.map((a,i)=>i).filter(i=>{const a=data.observations[i];return (a.ocid.toLowerCase().includes(q)||a.award_id.toLowerCase().includes(q))&&(c==="all"||a.currency===c)&&(r==="all"||r==="gaps"&&a.review_reasons.length>0||r==="none"&&!a.review_reasons.length||a.review_reasons.includes(r))});page=0;draw()}
async function main(){try{const r=await fetch("/api/ledger");if(!r.ok)throw Error();data=await r.json();$("ledger-kind").textContent=data.evidence_kind==="fictional_fixture"?"FICTIONAL FIXTURE · Not historical procurement findings.":"LOCAL UNVERIFIED LEDGER · Consistency checks are not source authentication.";$("cutoff").textContent=data.cutoff.slice(0,10);$("fingerprint").textContent=data.ledger_sha256;metric("Observed awards",data.summary.included_awards);metric("Observed processes",data.summary.observed_processes);metric("Release records",data.summary.release_count);metric("Attribution gaps",data.observations.filter(a=>a.review_reasons.length).length);
 for(const c of Object.keys(data.summary.currency_totals)){const o=el("option",c);o.value=c;$("currency").append(o)}
 $("query").oninput=filter;$("reason").onchange=filter;$("currency").onchange=filter;$("prev").onclick=()=>{if(page>0){page--;draw()}};$("next").onclick=()=>{if((page+1)*pageSize<filtered.length){page++;draw()}};
 filter();$("ready").hidden=false;}catch(e){$("error").textContent="Local evidence unavailable. No substitute observations displayed."}}
main();