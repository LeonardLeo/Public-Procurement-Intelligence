"use strict";
(() => {
    const $ = id => document.getElementById(id);
    const element = (tag, value, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; e.textContent = String(value); return e; };
    const count = value => { if (!Number.isSafeInteger(value) || value < 0) throw Error("Invalid count"); return value; };
    const fmt = value => count(value).toLocaleString("en-GB");
    const sum = obj => Object.values(obj).reduce((a,b)=>a+count(b),0);
    const amount = value => {
        if (typeof value !== "string" || !/^\d+(\.\d+)?$/.test(value)) throw Error("Invalid amount");
        const [whole,fraction=""] = value.split(".");
        return whole.replace(/\B(?=(\d{3})+(?!\d))/g,",") + "." + fraction.padEnd(2,"0");
    };
    const dl = (id, rows) => $(id).replaceChildren(...rows.map(([label,value]) => {
        const div = document.createElement("div"); div.append(element("dt",label),element("dd",value));return div;
    }));
    const metric = (label,value,sub) => { const div = element("div","","metric");div.append(element("small",label),element("strong",fmt(value)),element("span",sub,"sub"));return div; };
    const percent = v => v.percent===null ? "Not available" : v.percent+"% ("+fmt(v.numerator)+"/"+fmt(v.denominator)+")";
    let report;
    function draw() {
        const year = $("scotland-year").value, full = $("scotland-population").value === "full";
        const c = report.cohorts[year], all = c.scottish_award_list;
        const contracts = full ? all.contracts : c.observed_contracts;
        const bids = full ? all.bids : c.scottish_candidate_award_bids;
        const linked = contracts.counts.active_with_unique_same_release_award || 0;
        const missing = contracts.counts.linked_active_missing_or_invalid_value || 0;
        const selected = full ? "All supplied January to April award releases" : "Award releases matching January candidates";
        const latest = bids.latest_lot_counts, eligible = (latest.one||0)+(latest.multiple||0)+(latest.zero||0);
        $("scotland-metrics").replaceChildren(metric("Award-stage releases",bids.inventory.accepted_releases,selected),
            metric("Linked active contracts",linked,"Not active awards"),metric("Eligible latest lot counts",eligible,"Excludes ambiguous or invalid keys"),metric("Exact January matches",c.exact_ocid_matches_after_cross_cohort_exclusion,"After cross-year exclusions; tender cohort"));
        const values = Object.entries(contracts.currency_summary).map(([currency,v]) => {
            if (!/^[A-Z]{3}$/.test(currency)) throw Error("Invalid currency");
            const tr = document.createElement("tr");const th=element("th",currency);th.scope="row";
            tr.append(th,element("td",fmt(v.contract_count)),element("td",amount(v.observed_contract_value)));return tr;
        });
        if (!values.length) { const row=document.createElement("tr"), cell=element("td","No eligible reported values");cell.colSpan=3;row.append(cell);values.push(row); }
        $("scotland-values").replaceChildren(...values);
        $("scotland-value-note").textContent = fmt(missing)+" linked contracts lack a valid value. Currencies are reported separately; no conversion or expenditure claim.";
        const buckets = [["zero","Zero bids"],["one","One bid"],["multiple","Multiple bids"]];
        $("scotland-bids").replaceChildren(...buckets.map(([key,label])=>{
            const row=element("div","","network-bar"), line=document.createElement("div"), n=latest[key]||0;
            line.append(element("span",label),element("strong",fmt(n)));
            const bar=document.createElement("progress");bar.max=Math.max(1,eligible);bar.value=count(n);bar.setAttribute("aria-label",label+" among eligible latest lot counts");row.append(line,bar);return row;
        }));
        $("scotland-bid-note").textContent=fmt(bids.distinct_process_lot_keys-eligible)+" lot keys withheld or invalid. Denominator: "+fmt(eligible)+" eligible latest counts, not distinct bidders.";
        dl("scotland-coverage", [["Award releases with bid-count measure",fmt(bids.accepted_release_coverage.bid_count_measure_present||0)],["Award releases without statistics",fmt(bids.accepted_release_coverage.no_statistics||0)],["Raw bid observations",fmt(sum(bids.bid_count_observations))],["Repeated lot keys",fmt(bids.repeated_process_lot_keys)],["Distinct contract keys",fmt(contracts.distinct_contract_keys)],["Ambiguous or malformed contract keys",fmt(contracts.counts.ambiguous_or_malformed||0)],["Unresolved supplier references",fmt(contracts.supplier_reference_counts.unresolved||0)]]);
        dl("scotland-cohort", [["Tender processes",fmt(c.tender_processes)],["Exact matches before quarantine",fmt(c.exact_ocid_matches_before_quarantine)],["Cross-year tender exclusions",fmt(c.cross_cohort_tender_processes)],["Exact matches after cross-year exclusion",fmt(c.exact_ocid_matches_after_cross_cohort_exclusion)],["Exact match coverage",percent(c.match_coverage)]]);
        $("scotland-sources").replaceChildren(...report.inputs.filter(i=>String(i.year)===year).map(i=>{
            const row=element("div","","page-record");row.append(element("strong",year+" / "+String(i.month).padStart(2,"0")+" / "+i.role+", "+fmt(i.release_count)+" releases"),element("div",i.sha256,"hash"));return row;
        }));
        const modes=full?"full":"candidate";
        const measures=[["bid_measure_coverage","Award releases with bid-count measure"],["one_bid_share","One bid among eligible lot counts"],["multiple_bid_share","Multiple bids among eligible lot counts"],["valid_contract_value_coverage","Linked contracts with valid value"]];
        $("scotland-comparison").replaceChildren(...measures.map(([key,label])=>{
            const row=document.createElement("tr"),th=element("th",label);th.scope="row";
            row.append(th,...["2024","2025"].map(y=>element("td",percent(report.cohorts[y].descriptive[modes][key]))));return row;
        }));
        $("scotland-selection").textContent=year+", "+selected;
    }
    function fail() { $("scotland-study").hidden=true;$("scotland-status").textContent="The preserved Scottish aggregate is unavailable or failed validation."; }
    fetch("/api/scottish-summary",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Unavailable");return r.json();}).then(data=>{
        if(data.kind!=="scottish_descriptive_summary"||data.source_coverage_verified!==false)throw Error("Unexpected research profile");
        report=data;draw();$("scotland-study").hidden=false;$("scotland-status").textContent="";
        for(const id of ["scotland-year","scotland-population"])$(id).addEventListener("change",()=>{try{draw();}catch{fail();}});
    }).catch(fail);
})();
