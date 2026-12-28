import React, { useState } from "react";

// Instead of fixed personas, use trait-based selection
// Users can select multiple traits that define their taxpayer type

const traits = [
  { id: "salaried", label: "Salaried Employee", description: "Has salary income from employer", category: "income"},
  { id: "self_employed", label: "Self-Employed / Freelancer", description: "Has business/profession income", category: "income"},
  { id: "crypto_trader", label: "Crypto / VDA Trader", description: "Has crypto/VDA transactions, 1% TDS Sec 194S", category: "income"},
  { id: "has_capital_gains", label: "Capital Gains", description: "Has stock/equity/mutual fund sales", category: "income"},
  { id: "senior_citizen", label: "Senior Citizen (60-80)", description: "Age 60-80, different exemption limits", category: "profile"},
  { id: "super_senior", label: "Super Senior (80+)", description: "Age 80+, higher exemption limits", category: "profile"},
];

const traitDescriptions = {
  salaried: "Has salary income from employer - Form 16 required",
  self_employed: "Has business/profession income - ledger/maintenance required",
  crypto_trader: "Has crypto/VDA transactions - 1% TDS Sec 194S applies",
  has_capital_gains: "Has stock/equity/mutual fund sales - capital gains tax applicable",
  senior_citizen: "Age 60-80 - higher basic exemption ₹3L (new) / ₹5L (old)",
  super_senior: "Age 80+ - highest basic exemption ₹5L (new) / ₹5L (old)",
};

export const FirstRunModal: React.FC = () => {
  const [selectedTraits, setSelectedTraits] = useState<Set<string>>(new Set());
  const [showRegimeQuestion, setShowRegimeQuestion] = useState(false);
  const [selectedRegime, setSelectedRegime] = useState<string | null>(null);

  const toggleTrait = (id: string) => {
    setSelectedTraits((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(id)) {
        newSet.delete(id);
      } else {
        newSet.add(id);
      }
      return newSet;
    });
  };

  const traitsArray = Array.from(selectedTraits);
  const proceed = () => {
    if (traitsArray.length === 0) {
      // Default: show all if no traits selected
      setSelectedTraits(new Set(traits.map((t) => t.id)));
    } else {
      setShowRegimeQuestion(true);
    }
  };

  const finishOnboarding = () => {
    const regime = selectedRegime || "post-calculation";
    if (typeof window !== "undefined") {
      localStorage.setItem("taxpayer_traits", JSON.stringify(Array.from(selectedTraits)));
      localStorage.setItem("regime_selection", regime);
    }
    window.location.hash = "#/upload";
  };

  // Compute which buckets should be enabled based on selected traits
  const enabledBuckets = computeBucketsFromTraits(traitsArray);

  return (
    <div className="min-h-screen bg-gray-50 p-6 md:p-8">
      <div className="max-w-md mx-auto bg-white rounded-xl shadow-xl p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
          Welcome to TaxVault India
        </h2>
        
        {/* Traits Selection */}
        <div className="space-y-3 mb-6">
          {traits.map((trait) => (
            <div key={trait.id} className="flex items-center px-3 py-2 rounded-border hover:bg-gray-100">
              <input
                type="checkbox"
                id={`trait-${trait.id}`}
                checked={selectedTraits.has(trait.id)}
                onChange={() => toggleTrait(trait.id)}
                className="mr-2 rounded border-gray-300 cursor-pointer"
              />
              <span 
                className="text-gray-600 cursor-pointer select-none"
                onClick={(e) => {
                  e.stopPropagation();
                  toggleTrait(trait.id);
                }}
              >
                {trait.label}
              </span>
              <span className="text-xs text-gray-400 ml-2">{trait.description}</span>
            </div>
          ))}
        </div>

        {/* Trait Summary */}
        {selectedTraits.size > 0 && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4">
            <p className="text-gray-700 font-medium">
              Selected traits: {Array.from(selectedTraits).map(
                (id) => traits.find((t) => t.id === id)?.label || id
              ).join(", ")}
            </p>
          </div>
        )}

        {/* Regime Selection Question */}
        {selectedTraits.size > 0 && showRegimeQuestion && (
          <div className="mb-6 p-4 rounded-border bg-blue-50 border-b-2 border-blue-600">
            <p className="text-gray-800 font-medium mb-4">
              Do you want to select your tax regime now?
            </p>
            <div className="space-y-3">
              <label className="flex items-center px-3 py-2 rounded-border hover:bg-gray-100">
                <input
                  type="radio"
                  value="new"
                  checked={selectedRegime === "new"}
                  onChange={() => setSelectedRegime("new")}
                  className="mr-2 rounded border-gray-300"
                />
                <span className="text-gray-600">New Regime (Sec 115ACA) - Lower tax, fewer deductions</span>
              </label>
              <label className="flex items-center px-3 py-2 rounded-border hover:bg-gray-100">
                <input
                  type="radio"
                  value="old"
                  checked={selectedRegime === "old"}
                  onChange={() => setSelectedRegime("old")}
                  className="mr-2 rounded border-gray-300"
                />
                <span className="text-gray-600">Old Regime - Higher tax, but more deductions (80C, 80D, etc.)</span>
              </label>
            </div>
            <button
              onClick={() => setShowRegimeQuestion(false)}
              className="mt-4 w-full py-2 rounded-border bg-gray-200 text-gray-700 cancel-btn"
            >
              Skip for now (calculate later)
            </button>
          </div>
        )}

        {!selectedTraits.size > 0 && (
          <button
            onClick={proceed}
            className="w-full py-3 rounded-border bg-blue-600 text-white font-medium"
          >
            Select Your Traits →
          </button>
        )}

        {showRegime && (
          <button
            onClick={finishOnboarding}
            className="w-full py-3 rounded-border bg-green-600 text-white font-medium mt-4"
          >
            Finish Onboarding
          </button>
        )}
      </div>
    </div>
  );
};

/**
 * Compute which document buckets should be enabled based on selected traits
 */
const bucketTraitMap: Record<string, string[]> = {
  // Salary-related buckets
  salaried: ["tax_dept", "salary", "bank", "deductions"],
  self_employed: ["tax_dept", "bank", "deductions", "business"],
  crypto_trader: ["tax_dept", "crypto", "capital_gains", "deductions"],
  has_capital_gains: ["tax_dept", "capital_gains", "deductions"],
  
  // Profile-based
  senior_citizen: ["tax_dept", "salary", "bank", "deductions"],
  super_senior: ["tax_dept", "salary", "bank", "deductions"],
  
  // Combined traits - most important
  "salaried+crypto_trader": ["tax_dept", "salary", "crypto", "capital_gains", "deductions"],
  "self_employed+crypto_trader": ["tax_dept", "crypto", "business", "deductions"],
  "salaried+self_employed": ["tax_dept", "salary", "business", "bank", "deductions"],
  "salaried+has_capital_gains": ["tax_dept", "salary", "capital_gains", "bank", "deductions"],
  "self_employed+has_capital_gains": ["tax_dept", "business", "capital_gains", "bank", "deductions"],
};

/**
 * Compute enabled buckets from selected traits
 */
const computeBucketsFromTraits = (selectedTraitIds: Set<string>): typeof buckets => {
  // Start with all buckets
  const allBucketIds = new Set(buckets.map((b) => b.id));
  const enabledIds = new Set<string>();
  
  // Add buckets enabled by any trait
  for (const traitId of selectedTraitIds) {
    const traitBuckets = bucketTraitMap[traitId];
    if (traitBuckets) {
      traitBuckets.forEach((id) => enabledIds.add(id));
    }
  }
  
  // Also enable buckets if no specific trait matches but general categories
  // Default: enable core buckets that almost everyone needs
  enabledIds.add("tax_dept"); // Always show tax dept statements
  enabledIds.add("deductions"); // Almost everyone needs deduction proofs
  
  // Return only enabled buckets
  return buckets.filter((b) => enabledIds.has(b.id));
};
