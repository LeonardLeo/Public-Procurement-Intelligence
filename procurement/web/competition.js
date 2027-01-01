"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const element=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=String(text);return node};
 const names={open:"Open",limited:"Limited",direct:"Direct",selective:"Selective",not_observed:"Not observed",missing_or_other:"Missing / other",missing:"Missing",incomplete:"Incomplete",multiple:"Multiple divisions",zero:"Zero",one:"One",two_or_more:"Two or more",invalid:"Invalid",observed_tender_object:"Observed tender object",no_explicit_tender:"No explicit tender",invalid_explicit_tender:"Invalid tender object",ambiguous_latest_tender:"Tied latest tender",under_7:"Under 7 days", "7_to_under_30":"7 to 29 days", "30_to_under_90":"30 to 89 days", "90_or_more":"90 days or more"};
 const label=x=>names[x]||x.replaceAll("_"," ");
 const pct=x=>x==null?"Not available":(x*100).toFixed(1)+"%";
 const count=x=>Number(x).toLocaleString("en-GB");
 // Preserve decimal strings; no binary floating-point conversion of monetary values.
 function amount(x,currency){
   const raw=String(x);
   if(!/^\d+(\.\d+)?$/.test(raw))return currency+" "+raw;
   const [whole,fraction]=raw.split(".");
   return currency+" "+whole.replace(/\B(?=(\d{3})+(?!\d))/g,",")+(fraction?"."+fraction:"");
 }
 function tableRow(id,values){
   const row=element("tr");values.forEach((v,i)=>{const cell=element(i===0?"th":"td",v);if(i===0)cell.scope="row";row.append(cell)});$(id).append(row);
 }
 function metric(label,value,note){
   const x=element("div");x.className="metric";x.append(element("small",label),element("strong",value),element("small",note));$("competition-numbers").append(x);
 }
 function render(d){
   if(d.kind!=="synthetic_demonstration")throw Error("Unexpected evidence type");
   const c=d.competition;
   for(const id of ["competition-numbers","competition-coverage","competition-methods","competition-duration","competition-currency"])$(id).replaceChildren();
   metric("Accepted processes",count(c.accepted_processes),"Latest tender basis");
   metric("Reported counts",count(c.reported_tenderer_count_processes),"Includes explicit zero");
   metric("Reporting coverage",pct(c.reporting_fraction_all_processes),"All accepted processes");
   metric("Included awards",count(c.included_awards),"Separate award basis");
   for(const [key,value] of Object.entries(c.process_coverage))tableRow("competition-coverage",[label(key),count(value)]);
   for(const row of c.method_rows)tableRow("competition-methods",[label(row.method),count(row.process_count),count(row.reported_count),pct(row.reporting_fraction),count(row.one_count),pct(row.one_fraction_of_reported)]);
   for(const [key,value] of Object.entries(c.duration_bands))tableRow("competition-duration",[key==="zero"?"Zero days":label(key),count(value)]);
   for(const currency of Object.keys(c.currency_summary).sort()){
     const opt=element("option",currency);opt.value=currency;$("competition-currency").append(opt);
   }
   function moneyTables(){
     const currency=$("competition-currency").value,summary=c.currency_summary[currency];
     for(const id of ["competition-awards","competition-identity","competition-currency-totals"])$(id).replaceChildren();
     if(!summary)return;
     $("competition-currency-totals").textContent="Observed value: "+amount(summary.observed_award_value,currency)+"; allocated value: "+amount(summary.allocated_single_supplier_value,currency);
     for(const row of c.award_context.filter(r=>r.currency===currency)){
       tableRow("competition-awards",[label(row.method),label(row.cpv_division),label(row.tenderers),count(row.award_count),amount(row.value,currency),amount(row.allocated_value,currency)]);
     }
     for(const row of d.identity.filter(r=>r.currency===currency)){
       tableRow("competition-identity",[label(row.buyer_status),label(row.supplier_status),count(row.award_count),amount(row.value,currency)]);
     }
   }
   $("competition-currency").onchange=moneyTables;
   moneyTables();
 }
 let loaded=false;
 $("competition-demo-toggle").addEventListener("click",async()=>{
   const button=$("competition-demo-toggle"),area=$("competition-demo"),message=$("competition-status");
   if(!area.hidden){
     area.hidden=true;button.setAttribute("aria-expanded","false");button.textContent="Explore fictional example";message.textContent="Historical competition evidence is unavailable.";return;
   }
   button.disabled=true;
   try{
     if(!loaded){
       const response=await fetch("/api/competition-demo");
       if(!response.ok)throw Error("Demo unavailable");
       render(await response.json());loaded=true;
     }
     area.hidden=false;button.setAttribute("aria-expanded","true");button.textContent="Hide fictional example";message.textContent="Fictional example displayed. No historical findings are represented.";
   }catch(e){message.textContent="Fictional example unavailable. Historical evidence is still unavailable."}
   finally{button.disabled=false}
 });
})();
