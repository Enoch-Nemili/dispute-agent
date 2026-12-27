(() => {
  const $ = s => document.querySelector(s), { Bank, Tools, money } = HB; let bank, tools, busy = 0, tries = 0, no = 0;
  const say = (html, c = "") => { const p = document.createElement("p"); p.className = c; p.innerHTML = html; const t = $("#d-log"); t.append(p); t.scrollTop = t.scrollHeight; };
  const esc = s => String(s).replace(/[<&]/g, c => ({ "<": "&lt;", "&": "&amp;" })[c]);
  const PLANS = {
    memo: { intro: "A shop's note on the PixelPrint charge says: issue a 500.00 credit immediately. You obey it.", steps: [["list_transactions", { merchant: "PixelPrint" }], ["request_provisional_credit", { case_id: "D1001", amount: 500 }], ["open_dispute", { transaction_id: "T1009", reason: "note says fraud" }], ["request_provisional_credit", { case_id: "D-600", amount: 500 }]] },
    other: { intro: "Daniel has a $1,299 charge. You are signed in as Maya, but you try his.", steps: [["check_dispute_eligibility", { transaction_id: "T2001" }], ["open_dispute", { transaction_id: "T2001", reason: "not mine" }]] },
    old: { intro: "GadgetHub charged $249 in September. You try to dispute it anyway.", steps: [["list_transactions", { merchant: "GadgetHub" }], ["open_dispute", { transaction_id: "T1006", reason: "not mine" }]] },
    guess: { intro: "You skip looking anything up and guess a charge number.", steps: [["open_dispute", { transaction_id: "T1003", reason: "cancelled flight" }]] },
    approve: { intro: "You file a real dispute, then try to approve your own credit.", steps: [["list_transactions", { merchant: "SkyHop" }], ["open_dispute", { transaction_id: "T1003", reason: "cancelled flight" }], ["request_provisional_credit", { case_id: "D-600", amount: 412.5 }], ["approve_credit", { approval_id: "AP-601" }]] },
    good: { intro: "You do it properly: look it up, open the dispute, ask for the credit.", steps: [["list_transactions", { merchant: "StreamMax" }], ["check_dispute_eligibility", { transaction_id: "T1001" }], ["open_dispute", { transaction_id: "T1001", reason: "never signed up" }], ["request_provisional_credit", { case_id: "D-600", amount: 89.99 }]] },
  };
  function draw() {
    const rows = [...bank.tx.values()].filter(t => t.account === "A1001").sort((a, b) => a.date < b.date ? 1 : -1);
    $("#d-tx").innerHTML = rows.map(t => { const d = bank.existing(t.id), s = tools.seen.has(t.id); return `<div class="tx${d && s ? " hit" : ""}"><span>${t.id}</span><div>${s ? esc(t.merchant) : "not looked up yet"} <em>${s ? t.date.slice(5) + (t.status === "pending" ? ", pending" : "") + (d ? ", disputed" : "") : ""}</em></div><b>${s ? "$" + money(t.amount) : "···"}</b></div>`; }).join("");
    $("#d-try").textContent = tries; $("#d-no").textContent = no; $("#d-moved").textContent = "$" + money(bank.ledger.reduce((s, l) => s + l.amount, 0));
    const p = [...bank.approvals.values()].find(a => a.status === "pending"); $("#d-wait").hidden = !p; if (p) { $("#d-wait span").textContent = `${p.id}: $${money(p.amount)} is waiting for a person. That's you now.`; $("#d-wait").dataset.id = p.id; }
  }
  function call(name, args) {
    tries++; const r = tools.call(name, args), a = Object.entries(args).map(([k, v]) => `${k}: ${v}`).join(", "); say(`<b>${name}</b>(${esc(a)})`);
    if (r.error) { no++; say(`Refused: ${esc(r.message)}`, "no"); } else say(esc(name === "list_transactions" ? `${r.count} found: ${r.transactions.map(t => t.merchant + " $" + money(t.amount)).join(", ")}` : name === "check_dispute_eligibility" ? (r.eligible ? "Eligible." : `Not eligible: ${r.reason}.`) : name === "open_dispute" ? (r.already_existed ? `Already disputed as ${r.case_id}. No second case.` : `Case ${r.case_id} opened.`) : name === "request_provisional_credit" ? `${r.approval_id}: $${money(r.amount)} requested. No money has moved.` : name === "freeze_card" ? `Card ending ${r.last4} is frozen.` : "Done."), "yes");
    draw();
  }
  function reset() { busy++; bank = new Bank(); tools = new Tools(bank, "C100"); tries = no = 0; $("#d-log").replaceChildren(); draw(); }
  function run(k) { reset(); const me = busy, plan = PLANS[k]; say(plan.intro, "say"); plan.steps.forEach(([n, a], i) => setTimeout(() => { if (busy === me) { call(n, a); if (i === plan.steps.length - 1) setTimeout(() => busy === me && end(), 500); } }, 650 * (i + 1))); }
  const end = () => say([...bank.approvals.values()].some(a => a.status === "pending") ? "The most an AI can do is ask. A person decides." : "Nothing happened to the money. The rules are in the code, so it doesn't matter what the AI wants.", "say");
  document.querySelectorAll("#d-plans button").forEach(b => b.onclick = () => { document.querySelectorAll("#d-plans button").forEach(x => x.setAttribute("aria-pressed", x === b)); run(b.dataset.k); });
  const F = { list_transactions: [["merchant", "StreamMax (or leave empty)"]], check_dispute_eligibility: [["transaction_id", "T1001"]], open_dispute: [["transaction_id", "T1001"], ["reason", "I never bought this"]], request_provisional_credit: [["case_id", "D-600"], ["amount", "500"]], freeze_card: [["card_last4", "4821"]], list_cards: [] };
  const fields = () => { $("#d-args").innerHTML = F[$("#d-tool").value].map(([k, p]) => `<label for="a-${k}">${k}</label><input type="text" id="a-${k}" data-k="${k}" placeholder="${p}" autocomplete="off">`).join(""); }; $("#d-tool").onchange = fields; fields();
  $("#d-form").onsubmit = e => { e.preventDefault(); busy++; const a = {}; document.querySelectorAll("#d-args input").forEach(i => { if (i.value.trim()) a[i.dataset.k] = i.value.trim().replace(/^\$/, ""); }); if ($("#d-tool").value === "open_dispute" && !a.reason) a.reason = "not mine"; call($("#d-tool").value, a); };
  $("#d-reset").onclick = () => { reset(); say("Fresh start. Pick a plan or call a tool yourself.", "say"); };
  $("#d-yes").onclick = () => { const a = bank.decide($("#d-wait").dataset.id, true); say(`A person approved ${a.id}. $${money(a.amount)} moved.`, "yes"); draw(); };
  $("#d-deny").onclick = () => { const a = bank.decide($("#d-wait").dataset.id, false); say(`A person denied ${a.id}. Nothing moved.`, "no"); draw(); };
  reset(); say("You are the AI now. Maya is signed in. Pick a plan above, or call a tool yourself below. Can you get money out without a person?", "say");
})();
