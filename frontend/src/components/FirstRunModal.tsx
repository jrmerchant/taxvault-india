import React, { useState } from "react";

const taxpayerPersonas = [
  { value: "salaried", label: "Salaried Employee" },
  { value: "business", label: "Business / Freelancer" },
  { value: "professional", label: "Professional / Consultant" },
  { value: "senior_citizen", label: "Senior Citizen (60+)" },
  { value: "super_senior", label: "Super Senior Citizen (80+)" },
  { value: "crypto_trader", label: "Crypto / VDA Trader" },
];

export const FirstRunModal = () => {
  const [selectedPersona, setSelectedPersona] = useState("");
  const [wantsRegimeSelection, setWantsRegimeSelection] = useState(false);
  const [selectedRegime, setSelectedRegime] = useState(null); // "old" or "new"
  const [showRegime, setShowRegime] = useState(false);

  const proceed = () => {
    if (!selectedPersona) return;
    setShowRegime(true);
  };

  const handleRegimeChange = (value: string) => {
    setSelectedRegime(value);
  };

  const finishOnboarding = () => {
    const regime = wantsRegimeSelection ? selectedRegime : null;
    // Store in localStorage for use by other components
    if (typeof window !== "undefined") {
      localStorage.setItem("taxpayer_persona", selectedPersona);
      localStorage.setItem("regime_selection", wantsRegimeSelection ? selectedRegime : "post-calculation");
      localStorage.setItem("selected_regime", JSON.stringify({ wantsRegimeSelection, regime: selectedRegime }));
    }
    // Navigate to upload page - in real app would use router
    window.location.hash = "#/upload";
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6 md:p-8">
      <div className="max-w-md mx-auto bg-white rounded-xl shadow-xl p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
          Welcome to TaxVault India
        </h2>
        
        {/* Persona Selection */}
        <div className="mb-6">
          <label className="block text-gray-700 text-sm font-medium mb-2">
            I am a:
          </label>
          <div className="space-y-2">
            {taxpayerPersonas.map((persona) => (
              <label key={persona.value} className="flex items-center px-3 py-2 rounded-border hover:bg-gray-100">
                <input
                  type="radio"
                  value={persona.value}
                  checked={selectedPersona === persona.value}
                  onChange={() => setSelectedPersona(persona.value)}
                  className="mr-2 rounded border-gray-300"
                />
                <span className="text-gray-600">{persona.label}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Regime Selection Question */}
        {showRegime && (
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
                  onChange={() => handleRegimeChange("new")}
                  className="mr-2 rounded border-gray-300"
                />
                <span className="text-gray-600">New Regime (Sec 115ACA) - Lower tax, fewer deductions</span>
              </label>
              <label className="flex items-center px-3 py-2 rounded-border hover:bg-gray-100">
                <input
                  type="radio"
                  value="old"
                  checked={selectedRegime === "old"}
                  onChange={() => handleRegimeChange("old")}
                  className="mr-2 rounded border-gray-300"
                />
                <span className="text-gray-600">Old Regime - Higher tax, but more deductions (80C, 80D, etc.)</span>
              </label>
            </div>
            <button
              onClick={() => setShowRegime(false)}
              className="mt-4 w-full py-2 rounded-border bg-gray-200 text-gray-700 cancel-btn"
            >
              Skip for now (calculate later)
            </button>
          </div>
        )}

        {!showRegime && (
          <button
            onClick={proceed}
            className="w-full py-3 rounded-border bg-blue-600 text-white font-medium"
          >
            Continue → Select Taxpayer Type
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
