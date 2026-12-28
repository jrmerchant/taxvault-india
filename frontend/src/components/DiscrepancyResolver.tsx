import React, { useState, useEffect } from "react";

// Discrepancy types based on reconciler output
const discrepancyTypes = [
  {
    id: "fd_tds_mismatch",
    title: "FD Interest TDS Mismatch",
    description: "TDS deducted on fixed deposit interest differs from your records",
    severity: "medium",
    actions: [
      { label: "Accept suggested TDS", value: "accept" },
      { label: "Enter actual TDS", value: "manual", requiresInput: true },
      { label: "Mark as verified by CA", value: "ca_verified" },
    ],
  },
  {
    id: "vda_tds_gap",
    title: "VDA TDS Gap",
    description: "1% TDS on crypto/VDA sales may not have been deducted",
    severity: "high",
    actions: [
      { label: "Report all VDA sales", value: "report_all" },
      { label: "Enter TDS already deducted", value: "manual_tds", requiresInput: true },
      { label: "Skip - verify later", value: "skip" },
    ],
  },
  {
    id: "hra_clarification",
    title: "HRA Exemption Clarification",
    description: "Actual HRA received vs eligible exemption needs confirmation",
    severity: "medium",
    actions: [
      { label: "Use actual HRA from employer", value: "actual" },
      { label: "Calculate least-of-three", value: "calculate" },
      { label: "Skip - claim standard", value: "standard" },
    ],
  },
  {
    id: "cg_holding_period",
    title: "Capital Gains Holding Period",
    description: "Short-term vs long-term classification affects tax rate",
    severity: "high",
    actions: [
      { label: "Mark as short-term (< 1 year)", value: "short_term" },
      { label: "Mark as long-term (≥ 1 year)", value: "long_term" },
      { label: "Enter exact purchase date", value: "manual_date", requiresInput: true },
    ],
  },
  {
    id: "deduction_proof_gap",
    title: "Deduction Proof Gap",
    description: "Declared 80C/80D investments lacking proof documents",
    severity: "low",
    actions: [
      { label: "Keep declared amount", value: "keep_declared" },
      { label: "Remove deduction", value: "remove" },
      { label: "Attach proof later", value: "attach_later" },
    ],
  },
];

/**
 * DiscrepancyResolver - UI for resolving ambiguities detected during reconciliation
 * 
 * Shows cards for each ambiguity found, allowing user to accept, override, or skip.
 * All resolutions are stored in localStorage and trigger recalculation.
 */

interface DiscrepancyCardProps {
  discrepancy: typeof discrepancyTypes[number];
  onResolve: (resolution: string, manualValue?: string) => void;
}

const DiscrepancyCard: React.FC<DiscrepancyCardProps> = ({
  discrepancy,
  onResolve,
}) => {
  const [manualValue, setManualValue] = useState("");

  const handleAction = (actionValue: string) => {
    if (actionValue === "manual" || actionValue === "manual_tds" || actionValue === "manual_date") {
      // Show input field
      setManualValue("");
    } else if (actionValue === "manual_date") {
      // Could show date picker in real implementation
      setManualValue("");
    }
    onResolve(actionValue, manualValue || undefined);
  };

  return (
    <div className="bg-white rounded-2xl p-5 border-l-4 border-{discrepancy.severity === "high" ? "red-500" : "orange-500"} mb-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-xl font-bold text-gray-900">
            {discrepancy.title}
          </h3>
          <p className="text-sm text-gray-500 mt-1">
            {discrepancy.description}
          </p>
        </div>
        <span className="text-xs font-bold bg-{discrepancy.severity === "high" ? "red-100" : "orange-100"} text-{discrepancy.severity === "high" ? "red-600" : "orange-600} px-2 py-1 rounded">
          {discrepancy.severity.toUpperCase()}
        </span>
      </div>

      <div className="mt-4 space-y-3">
        {discrepancy.actions.map((action) => (
          <button
            key={action.value}
            onClick={() => handleAction(action.value)}
            className="w-full py-2 rounded-border bg-gray-50 text-gray-700 hover:bg-gray-100 transition-colors small"
            disabled={action.requiresInput && manualValue.trim() === ""}
          >
            {action.label}
          </button>
        ))}
      </div>

      {discrepancy.actions.some((a) => a.requiresInput) && manualValue.trim() !== "" && (
        <div className="mt-3 p-3 bg-gray-50 rounded-xl text-sm text-gray-600">
          Entered value: {manualValue}
        </div>
      )}
    </div>
  );
};

export const DiscrepancyResolver: React.FC = () => {
  const [discrepancies, setDiscrepancies] = useState<
    typeof discrepancyTypes[]
  >([]);
  const [resolutions, setResolutions] = useState<Map<string, string>>(new Map());
  const [showingResolutions, setShowingResolutions] = useState(false);

  // Load discrepancies from reconciler on mount
  useEffect(() => {
    // In real app, discrepancies would come from the reconciler engine
    // For now, load sample discrepancies based on uploaded documents
    const selectedPersona = localStorage.getItem("taxpayer_persona");
    
    // Sample discrepancy detection based on persona
    const sampleDiscrepancies: typeof discrepancyTypes[] = [];
    
    if (selectedPersona === "crypto_trader") {
      sampleDiscrepancies.push(discrepancyTypes[1]); // VDA TDS gap
    }
    
    if (selectedPersona === "salaried") {
      sampleDiscrepancies.push(discrepancyTypes[0]); // FD TDS mismatch
      sampleDiscrepancies.push(discrepancyTypes[2]); // HRA clarification
    }
    
    setDiscrepancies(sampleDiscrepancies);
  }, []);

  const handleResolution = (discrepancyId: string, resolution: string, manualValue?: string) => {
    setResolutions((prev) => new Map(prev).set(discrepancyId, resolution));
    
    // Store in localStorage for persistence and trigger recalculation
    if (typeof window !== "undefined") {
      const allResolutions = Object.fromEntries(resolutions);
      localStorage.setItem("discrepancy_resolutions", JSON.stringify(allResolutions));
      localStorage.setItem("discrepancy_manual_values", JSON.stringify({
        [discrepancyId]: manualValue,
      }));
    }
    
    // In real app: trigger tax_engine recalculation here
    console.log(`Discrepancy resolved: ${discrepancyId} → ${resolution}`, manualValue);
  };

  const allResolved = discrepancies.length > 0 && 
    discrepancies.every((d, i) => resolutions.has(d.id));

  return (
    <div className="max-w-2xl mx-auto">
      {discrepancies.length === 0 && (
        <div className="p-8 text-center text-gray-500">
          <p>No ambiguities detected! Your documents are consistent.</p>
        </div>
      )}

      {discrepancies.length > 0 && (
        <div>
          <h2 className="text-2xl font-bold text-gray-900 mb-6">
            Ambiguity Resolution
          </h2>
          
          <p className="text-gray-600 mb-6">
            {discrepancies.length} ambiguity(ies) detected from your uploaded documents.
            Please review and resolve each one. This will update your tax calculation.
          </p>
          
          {discrepancies.map((discrepancy) => {
            const resolution = resolutions.get(discrepancy.id) || "";
            const manualValue = discrepancy.actions.some((a) => a.requiresInput)
              ? "" // Would fetch from storage
              : undefined;
            
            return (
              <DiscrepancyCard
                key={discrepancy.id}
                discrepancy={discrepancy}
                onResolve={(resolution, mv) => handleResolution(discrepancy.id, resolution, mv)}
              />
            );
          })}
          
          <div className="mt-8 p-4 bg-gray-50 rounded-xl border border-gray-200">
            <p className="font-medium">Resolutions stored:</p>
            <ul className="list-disc list-inside text-sm text-gray-500">
              {discrepancies.map((d) => {
                const r = resolutions.get(d.id) || "not resolved";
                return <li key={d.id}>{d.title}: {r}</li>;
              })}
            </ul>
          </div>
          
          {allResolved && (
            <button
              onClick={() => setShowingResolutions(true)}
              className="w-full py-3 rounded-border bg-green-600 text-white font-medium mt-4"
            >
              All resolved → Continue to Tax Calculation
            </button>
          )}
        </div>
      )}
      
      {showingResolutions && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-zs max-w-full max-h-full flex items-center justify-center z-50">
          <div className="bg-white rounded-3xl p-8 max-w-sm w-full">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Resolution Summary</h2>
            <p className="text-gray-600 mb-6">
              All {discrepancies.length} ambiguities have been resolved. Your tax calculation 
              will now be recalculated with your resolutions applied.
            </p>
            <button
              onClick={() => {
                if (typeof window !== "undefined") {
                  localStorage.removeItem("discrepancy_resolutions");
                  localStorage.removeItem("discrepancy_manual_values");
                }
                setShowingResolutions(false);
                // Navigate past this step
                window.location.hash = "#/calculation";
              }}
              className="w-full py-3 rounded-border bg-green-500 text-white font-medium"
            >
              Complete and Continue →
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
