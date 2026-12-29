"use client";

import { useEffect, useState } from "react";

type Health = { status: string; version: string; ty: string; privacy: string };
type Rules = {
  tax_year: string;
  new_regime_slabs: number;
  old_regime_slabs: number;
  CII: string;
  sections_80C_limit: number;
};
type TaxCalc = {
  regime: string;
  calculation: Record<string, string>;
};
type Compare = {
  comparison: {
    gross_total_income: string;
    total_deductions: string;
    new_regime_tax: string;
    old_regime_tax: string;
    tax_difference: string;
    recommended_regime: string;
  };
};

export default function DashboardPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [rules, setRules] = useState<Rules | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const [pan, setPan] = useState("ABCDE1234F");
  const [panResult, setPanResult] = useState<string | null>(null);

  const [income, setIncome] = useState("1200000");
  const [deductions, setDeductions] = useState("150000");
  const [regime, setRegime] = useState<"new" | "old">("new");
  const [age, setAge] = useState("30");
  const [isSalaried, setIsSalaried] = useState(true);
  const [taxResult, setTaxResult] = useState<TaxCalc | null>(null);
  const [compareResult, setCompareResult] = useState<Compare | null>(null);
  const [calcError, setCalcError] = useState<string | null>(null);

  const [reconcileResult, setReconcileResult] = useState<Record<string, unknown> | null>(null);
  const [inv80c, setInv80c] = useState("100000");
  const [tuition1, setTuition1] = useState("40000");
  const [tuition2, setTuition2] = useState("25000");
  const [sec80dSelf, setSec80dSelf] = useState("15000");
  const [sec80dParents, setSec80dParents] = useState("25000");
  const [eduAllowance, setEduAllowance] = useState("0");
  const [dedSummary, setDedSummary] = useState<{ total_eligible_deductions: string; warnings: string[] } | null>(null);

  useEffect(() => {
    Promise.all([
      fetch("/health").then((r) => r.json()),
      fetch("/api/rules/sync").then((r) => r.json()),
    ])
      .then(([h, ru]) => {
        setHealth(h);
        setRules(ru);
      })
      .catch(() => setApiError("Backend not reachable on http://localhost:8008"));
  }, []);

  async function validatePan(e: React.FormEvent) {
    e.preventDefault();
    setPanResult(null);
    const res = await fetch("/api/pan/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pan: pan.trim().toUpperCase() }),
    });
    const data = await res.json();
    setPanResult(res.ok ? `Valid (${data.pan}, taxpayer #${data.taxpayer_id})` : data.error || "Invalid PAN");
  }

  async function calculate(e: React.FormEvent) {
    e.preventDefault();
    setCalcError(null);
    setTaxResult(null);
    setCompareResult(null);
    try {
      const [cRes, cmpRes] = await Promise.all([
        fetch("/api/tax/calculate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            gross_total_income: Number(income),
            total_deductions: Number(deductions),
            regime,
            age: Number(age),
            is_salaried: isSalaried,
          }),
        }),
        fetch("/api/tax/compare-regimes", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            gross_total_income: Number(income),
            total_deductions: Number(deductions),
            age: Number(age),
            is_salaried: isSalaried,
          }),
        }),
      ]);
      const cData = await cRes.json();
      const cmpData = await cmpRes.json();
      if (!cRes.ok) throw new Error(cData.error || "Tax calculation failed");
      if (!cmpRes.ok) throw new Error(cmpData.error || "Regime comparison failed");
      setTaxResult(cData);
      setCompareResult(cmpData);
    } catch (err) {
      setCalcError(err instanceof Error ? err.message : "Request failed");
    }
  }

  async function computeDeductions(e: React.FormEvent) {
    e.preventDefault();
    const fees = [Number(tuition1), Number(tuition2)].filter((n) => n > 0);
    const res = await fetch("/api/deductions/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        section_80c_investments: Number(inv80c),
        child_tuition_fees: fees,
        section_80d_self: Number(sec80dSelf),
        section_80d_parents: Number(sec80dParents),
        self_senior: Number(age) >= 60,
        children_education_allowance_received: Number(eduAllowance),
        num_children: fees.length,
      }),
    });
    const data = await res.json();
    if (res.ok) {
      setDedSummary(data);
      setDeductions(data.total_eligible_deductions);
    }
  }

  async function runReconcile() {
    const res = await fetch("/api/reconcile/run", { method: "POST" });
    setReconcileResult(await res.json());
  }

  return (
    <div className="space-y-6">
      {/* Status Banner */}
      <section className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-semibold">Dashboard</h1>
            <p className="text-sm text-slate-600">
              {apiError ? apiError : health ? `Backend ${health.status} • v${health.version} • ${health.privacy}` : "Checking backend..."}
            </p>
          </div>
          {rules && (
            <div className="flex gap-3 text-xs">
              <span className="rounded bg-slate-100 px-2.5 py-1">TY {rules.tax_year}</span>
              <span className="rounded bg-slate-100 px-2.5 py-1">New slabs: {rules.new_regime_slabs}</span>
              <span className="rounded bg-slate-100 px-2.5 py-1">Old slabs: {rules.old_regime_slabs}</span>
              <span className="rounded bg-slate-100 px-2.5 py-1">80C: ₹{rules.sections_80C_limit.toLocaleString("en-IN")}</span>
            </div>
          )}
        </div>
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        {/* Tax Calculator */}
        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="mb-3 text-base font-semibold">Tax Calculator & Regime Compare</h2>
          <form onSubmit={calculate} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Gross Total Income (₹)</label>
              <input
                type="number"
                value={income}
                onChange={(e) => setIncome(e.target.value)}
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                min={1}
                required
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Total Deductions 80C/80D (₹)</label>
              <input
                type="number"
                value={deductions}
                onChange={(e) => setDeductions(e.target.value)}
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                min={0}
                required
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Regime</label>
              <select
                value={regime}
                onChange={(e) => setRegime(e.target.value as "new" | "old")}
                className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="new">New Regime (Sec 115ACA)</option>
                <option value="old">Old Regime (with deductions)</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Age</label>
                <input
                  type="number"
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
                  min={0}
                  max={120}
                  required
                />
              </div>
              <label className="mt-5 flex items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={isSalaried}
                  onChange={(e) => setIsSalaried(e.target.checked)}
                />
                Salaried / Pensioner
              </label>
            </div>
            <button
              type="submit"
              className="w-full rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              Calculate & Compare
            </button>
          </form>

          {calcError && <p className="mt-3 text-sm text-red-600">{calcError}</p>}

          {taxResult && (
            <div className="mt-4 rounded bg-slate-50 p-3 text-sm">
              <div className="font-medium capitalize">{taxResult.regime} Regime Breakdown</div>
              <dl className="mt-2 space-y-1 text-xs">
                <div className="flex justify-between"><dt>Taxable Income</dt><dd>₹{taxResult.calculation.total_income}</dd></div>
                <div className="flex justify-between"><dt>Rebate u/s 87A</dt><dd>₹{taxResult.calculation.rebate_u87a}</dd></div>
                <div className="flex justify-between"><dt>Cess (4%)</dt><dd>₹{taxResult.calculation.cess_4_percent}</dd></div>
                <div className="flex justify-between border-t border-slate-200 pt-1 font-semibold">
                  <dt>Total Tax Payable</dt><dd>₹{taxResult.calculation.total_tax_payable}</dd>
                </div>
              </dl>
            </div>
          )}

          {compareResult && (
            <div className="mt-3 rounded border border-emerald-200 bg-emerald-50 p-3 text-xs">
              <div className="font-semibold text-emerald-900">
                Recommended: {compareResult.comparison.recommended_regime.toUpperCase()} Regime
              </div>
              <div className="mt-1 flex justify-between text-emerald-800">
                <span>New: ₹{compareResult.comparison.new_regime_tax}</span>
                <span>Old: ₹{compareResult.comparison.old_regime_tax}</span>
                <span>Diff: ₹{compareResult.comparison.tax_difference}</span>
              </div>
            </div>
          )}
        </section>

        {/* Right column: PAN + Reconciliation */}
        <div className="space-y-6">
          <section className="rounded-lg border border-slate-200 bg-white p-5">
            <h2 className="mb-3 text-base font-semibold">PAN Validator</h2>
            <form onSubmit={validatePan} className="flex gap-2">
              <input
                type="text"
                value={pan}
                onChange={(e) => setPan(e.target.value)}
                placeholder="ABCDE1234F"
                className="flex-1 rounded border border-slate-300 px-3 py-2 text-sm uppercase"
                maxLength={10}
              />
              <button
                type="submit"
                className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
              >
                Validate
              </button>
            </form>
            {panResult && <p className="mt-2 text-sm text-slate-700">{panResult}</p>}
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5">
            <h2 className="mb-1 text-base font-semibold">Old Regime Deductions Helper</h2>
            <p className="mb-3 text-xs text-slate-600">
              Enforces ₹1.5L 80C cap (max 2 children tuition), 80D caps, and Sec 10(14) allowance.
            </p>
            <form onSubmit={computeDeductions} className="grid grid-cols-2 gap-2.5 text-xs">
              <label>
                80C Investments (₹)
                <input type="number" min={0} value={inv80c} onChange={(e) => setInv80c(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <label>
                Child 1 Tuition (₹)
                <input type="number" min={0} value={tuition1} onChange={(e) => setTuition1(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <label>
                Child 2 Tuition (₹)
                <input type="number" min={0} value={tuition2} onChange={(e) => setTuition2(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <label>
                Edu Allowance (₹/yr)
                <input type="number" min={0} value={eduAllowance} onChange={(e) => setEduAllowance(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <label>
                80D Self/Family (₹)
                <input type="number" min={0} value={sec80dSelf} onChange={(e) => setSec80dSelf(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <label>
                80D Parents (₹)
                <input type="number" min={0} value={sec80dParents} onChange={(e) => setSec80dParents(e.target.value)} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5" />
              </label>
              <button type="submit" className="col-span-2 mt-1 rounded border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-50">
                Apply Eligible Deductions to Calculator
              </button>
            </form>
            {dedSummary && (
              <div className="mt-2.5 space-y-1 rounded bg-slate-50 p-2.5 text-xs">
                <div className="font-semibold">Eligible Old Regime Total: ₹{dedSummary.total_eligible_deductions}</div>
                {dedSummary.warnings.map((w, i) => (
                  <p key={i} className="text-amber-700">{w}</p>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5">
            <h2 className="mb-2 text-base font-semibold">3-Way Reconciliation</h2>
            <p className="mb-3 text-xs text-slate-600">
              Checks AIS vs Form 26AS vs Bank/VDA records.
            </p>
            <button
              onClick={runReconcile}
              className="rounded border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-50"
            >
              Run Reconciliation
            </button>
            {reconcileResult && (
              <pre className="mt-3 max-h-56 overflow-auto rounded bg-slate-50 p-3 text-xs">
                {JSON.stringify(reconcileResult, null, 2)}
              </pre>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
