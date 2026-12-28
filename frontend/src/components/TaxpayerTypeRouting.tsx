import React from "react";

/**
 * TaxpayerTypeRouting - Shows/hides upload buckets based on selected traits
 * 
 * Reads taxpayer traits from localStorage (set during FirstRunModal with trait-based selection)
 * and determines which of the document buckets should be visible/enabled.
 * 
 * Also suggests ITR type based on trait combination.
 */

const traitDescriptions = {
  salaried: "Salaried Employee - Form 16, salary details",
  self_employed: "Self-Employed / Freelancer - Business income, ledger required",
  crypto_trader: "Crypto / VDA Trader - VDA transactions, 1% TDS Sec 194S",
  has_capital_gains: "Capital Gains - Stock/equity/mutual fund sales",
  senior_citizen: "Senior Citizen (60-80) - Higher exemption limits",
  super_senior: "Super Senior (80+) - Highest exemption limits",
};

/**
 * Get the enabled buckets for the current selected traits
 * Returns bucket IDs that should be shown in UploadBucketGrid
 */
export const getEnabledBuckets = (traits: string[]): { id: string; label: string; alwaysEnabled: boolean }[] => {
  // Start with buckets that are always enabled
  const alwaysEnabled = [
    { id: "tax_dept", label: "Tax Dept Statements", alwaysEnabled: true },
    { id: "deductions", label: "Deductions / Exemptions (80C/80D)", alwaysEnabled: true },
    { id: "bank", label: "Bank / Interest Statements", alwaysEnabled: true },
  ];
  
  // Add buckets based on traits
  const traitBased: typeof alwaysEnabled = [];
  const selectedTraits = new Set(traits);
  
  if (selectedTraits.has("salaried") || selectedTraits.has("self_employed")) {
    traitBased.push({ id: "salary", label: "Salary / Employer Proofs", alwaysEnabled: false });
  }
  
  if (selectedTraits.has("crypto_trader")) {
    traitBased.push({ id: "crypto", label: "Crypto / VDA Transactions", alwaysEnabled: false });
  }
  
  if (selectedTraits.has("has_capital_gains")) {
    traitBased.push({ id: "capital_gains", label: "Capital Gains", alwaysEnabled: false });
  }
  
  if (selectedTraits.has("senior_citizen")) {
    traitBased.push({ id: "senior_info", label: "Senior Citizen Benefits", alwaysEnabled: false });
  }
  
  if (selectedTraits.has("super_senior")) {
    traitBased.push({ id: "super_senior_info", label: "Super Senior Benefits", alwaysEnabled: false });
  }
  
  // Self-employed adds business bucket
  if (selectedTraits.has("self_employed")) {
    traitBased.push({ id: "business", label: "Business / Freelance Records", alwaysEnabled: false });
  }
  
  // Combine and deduplicate
  const allBuckets: typeof [...alwaysEnabled, ...traitBased] = [
    ...alwaysEnabled,
    ...traitBased,
  ];
  
  // Remove duplicates by id
  const seen = new Set<string>();
  return allBuckets.filter((b) => {
    if (seen.has(b.id)) return false;
    seen.add(b.id);
    return true;
  });
};

/**
 * Get suggested ITR type and bucket configuration for the current traits
 */
export const getSuggestedITRAndBuckets = (traits: string[]): { 
  itrType: string; 
  itrLabel: string; 
  enabledBuckets: { id: string; label: string; alwaysEnabled: boolean }[];
} => {
  const selectedTraits = new Set(traits);
  
  // Determine ITR type based on traits
  let itrType = "ITR-1";
  let itrLabel = "ITR-1 (Sahaj) - Salary < ₹50L, no capital gains";
  
  const hasBusiness = selectedTraits.has("self_employed");
  const hasCrypto = selectedTraits.has("crypto_trader");
  const hasCG = selectedTraits.has("has_capital_gains");
  const isSenior = selectedTraits.has("senior_citizen");
  const isSuperSenior = selectedTraits.has("super_senior");
  
  if (hasBusiness || hasCrypto) {
    itrType = "ITR-3";
    itrLabel = "ITR-3 - Business/profession income (incl. crypto)";
  } else if (hasCG && !hasBusiness) {
    itrType = "ITR-2";
    itrLabel = "ITR-2 - No business income, has capital gains";
  } else if (isSuperSenior) {
    itrType = "ITR-1";
    itrLabel = "ITR-1 (Sahaj) - Super senior, salary < ₹50L";
  } else if (isSenior) {
    itrType = "ITR-1";
    itrLabel = "ITR-1 (Sahaj) - Senior citizen, salary < ₹50L";
  }
  
  const enabledBuckets = getEnabledBuckets(traits);
  
  return { itrType, itrLabel, enabledBuckets };
};

/**
 * Render the taxpayer routing info as a badge/component
 */
export const TaxpayerTypeBadge: React.FC = ({ traits }: { traits: string[] }) => {
  const { itrType, itrLabel } = getSuggestedITRAndBuckets(traits);
  
  if (traits.length === 0) {
    return null;
  }
  
  const traitLabels = traits.map((t) => {
    if (t in traitDescriptions) return traitDescriptions[t as keyof typeof traitDescriptions];
    return t;
  });
  
  return (
    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
      <div className="flex items-center gap-2">
        <span className="text-blue-600 font-medium">
          Traits: {traitLabels.join(", ")}
        </span>
      </div>
      {itrLabel && (
        <div className="mt-2 small text-blue-700">
          Suggested: {itrLabel}
        </div>
      )}
    </div>
  );
};
