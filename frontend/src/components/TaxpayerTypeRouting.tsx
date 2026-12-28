import React from "react";

/**
 * TaxpayerTypeRouting - Shows/hides upload buckets based on selected persona
 * 
 * Reads taxpayer persona from localStorage (set during FirstRunModal)
 * and determines which of the 7 document buckets should be visible/enabled.
 * 
 * Also suggests ITR type based on persona selection.
 */

const taxpayerPersonas = {
  salaried: {
    label: "Salaried Employee",
    itrType: "ITR-1",
    itrLabel: "ITR-1 (Sahaj) - Salary < ₹50L, no capital gains",
    enabledBuckets: ["tax_dept", "salary", "bank", "deductions"],
    excludedBuckets: ["capital_gains", "crypto", "business"],
  },
  business: {
    label: "Business / Freelancer",
    itrType: "ITR-3",
    itrLabel: "ITR-3 - Business/profession income",
    enabledBuckets: ["tax_dept", "bank", "business", "deductions"],
    excludedBuckets: ["salary", "capital_gains", "crypto"],
  },
  professional: {
    label: "Professional / Consultant",
    itrType: "ITR-3",
    itrLabel: "ITR-3 - Professional income",
    enabledBuckets: ["tax_dept", "bank", "business", "deductions"],
    excludedBuckets: ["salary", "capital_gains", "crypto"],
  },
  senior_citizen: {
    label: "Senior Citizen (60+)",
    itrType: "ITR-1",
    itrLabel: "ITR-1 (Sahaj) - Senior citizen, salary < ₹50L",
    enabledBuckets: ["tax_dept", "salary", "bank", "deductions"],
    excludedBuckets: ["capital_gains", "crypto", "business"],
  },
  super_senior: {
    label: "Super Senior Citizen (80+)",
    itrType: "ITR-1",
    itrLabel: "ITR-1 (Sahaj) - Super senior, salary < ₹50L",
    enabledBuckets: ["tax_dept", "salary", "bank", "deductions"],
    excludedBuckets: ["capital_gains", "crypto", "business"],
  },
  crypto_trader: {
    label: "Crypto / VDA Trader",
    itrType: "ITR-3",
    itrLabel: "ITR-3 - Crypto business income",
    enabledBuckets: ["tax_dept", "crypto", "capital_gains", "deductions"],
    excludedBuckets: ["salary", "business"],
  },
};

/**
 * Get the enabled buckets for the current selected persona
 * Returns bucket IDs that should be shown in UploadBucketGrid
 */
export const getEnabledBuckets = (): { id: string; label: string }[] => {
  const selectedPersona = localStorage.getItem("taxpayer_persona");
  
  if (!selectedPersona || !taxpayerPersonas[selectedPersona]) {
    // Default to showing all buckets if no persona selected
    return [
      { id: "tax_dept", label: "Tax Dept Statements" },
      { id: "salary", label: "Salary / Employer Proofs" },
      { id: "bank", label: "Bank / Interest Statements" },
      { id: "capital_gains", label: "Capital Gains" },
      { id: "crypto", label: "Crypto / VDA Transactions" },
      { id: "deductions", label: "Deductions / Exemptions" },
      { id: "business", label: "Business / Freelance Records" },
    ];
  }
  
  const persona = taxpayerPersonas[selectedPersona as keyof typeof taxpayerPersonas];
  return persona.enabledBuckets.map((id) => ({
    id,
    label: `${id.replace(/_/g, " ")} ${id === "deductions" ? "(80C/80D/80G)" : ""}`.trim(),
  }));
};

/**
 * Get suggested ITR type and label for the current persona
 */
export const getSuggestedITR = (): { type: string; label: string } | null => {
  const selectedPersona = localStorage.getItem("taxpayer_persona");
  
  if (!selectedPersona || !taxpayerPersonas[selectedPersona]) {
    return null;
  }
  
  const persona = taxpayerPersonas[selectedPersona as keyof typeof taxpayerPersonas];
  return {
    type: persona.itrType,
    label: persona.itrLabel,
  };
};

/**
 * Render the taxpayer routing info as a badge/component
 */
export const TaxpayerTypeBadge: React.FC = () => {
  const selectedPersona = localStorage.getItem("taxpayer_persona");
  const suggestedITR = getSuggestedITR();
  
  if (!selectedPersona) {
    return null;
  }
  
  const persona = taxpayerPersonas[selectedPersona as keyof typeof taxpayerPersonas];
  
  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
      <div className="flex items-center gap-2">
        <span className="text-blue-600 font-medium">
          {persona.label}
        </span>
      </div>
      {suggestedITR && (
        <div className="mt-2 small text-blue-700">
          Suggested: {suggestedITR.label}
        </div>
      )}
    </div>
  );
};
