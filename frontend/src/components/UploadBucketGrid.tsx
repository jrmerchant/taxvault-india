import React, { useState, useEffect } from "react";

// Bucket definitions match Indian taxpayer document categories
const buckets = [
  {
    id: "tax_dept",
    title: "Tax Dept Statements",
    description: "AIS, 26AS, Income Tax Department pre-fill",
    acceptedTypes: [".pdf", ".json", ".csv"],
    enabledPersonas: ["salaried", "professional", "senior_citizen", "super_senior"],
    dropText: "Drag AIS JSON / 26AS PDF / Form 26AS",
    placeholder: "Upload AIS JSON or 26AS statement",
  },
  {
    id: "salary",
    title: "Salary / Employer Proofs",
    description: "Form 16, salary slips, employer declarations",
    acceptedTypes: [".pdf", ".txt"],
    enabledPersonas: ["salaried", "senior_citizen", "super_senior"],
    dropText: "Drag Form 16 / Salary Slip",
    placeholder: "Upload Form 16 (password: pan + DOB)",
  },
  {
    id: "bank",
    title: "Bank / Interest Statements",
    description: "Bank statements, FD interest, savings account details",
    acceptedTypes: [".pdf", ".csv", ".xlsx", ".xls"],
    enabledPersonas: ["salaried", "business", "professional"],
    dropText: "Drag Bank Statement / FD Certificate",
    placeholder: "Upload bank statement CSV or PDF",
  },
  {
    id: "capital_gains",
    title: "Capital Gains",
    description: "Stock/equity sales, mutual fund transactions, property sales",
    acceptedTypes: [".csv", ".xlsx", ".xls"],
    enabledPersonas: ["business", "professional", "crypto_trader"],
    dropText: "Drag Capital Gains CSV / Statement",
    placeholder: "Upload CG statement CSV",
  },
  {
    id: "crypto",
    title: "Crypto / VDA Transactions",
    description: "All crypto exchanges, FIFO calculation, 1% TDS Sec 194S",
    acceptedTypes: [".csv", ".xlsx", ".xls"],
    enabledPersonas: ["crypto_trader"],
    dropText: "Drag Crypto CSV / Exchange Export",
    placeholder: "Upload crypto transaction CSV",
  },
  {
    id: "deductions",
    title: "Deductions / Exemptions",
    description: "80C, 80D, 80G proofs, HRA declaration, home loan",
    acceptedTypes: [".json", ".pdf", ".csv"],
    enabledPersonas: ["salaried", "business", "professional", "senior_citizen"],
    dropText: "Drag Deduction Proofs / Investment Declarations",
    placeholder: "Upload 80C/80D proof declarations",
  },
  {
    id: "business",
    title: "Business / Freelance Records",
    description: "Ledger, invoices, expense receipts, GSTR (if applicable)",
    acceptedTypes: [".pdf", ".csv", ".xlsx", ".txt"],
    enabledPersonas: ["business"],
    dropText: "Drag Business Records / Invoices",
    placeholder: "Upload business ledger or invoices",
  },
];

interface BucketDropZoneProps {
  bucket: typeof buckets[number];
  onFileSelect: (file: File) => void;
  onRemove: (fileId: string) => void;
}

const BucketDropZone: React.FC<BucketDropZoneProps> = ({
  bucket,
  onFileSelect,
  onRemove,
}) => {
  const [acceptedFiles, setAcceptedFiles] = useState<File[]>([]);

  const handleDrop = (files: File[]) => {
    const validFiles = files.filter((file) => {
      const ext = `.${file.name.split(".").pop()?.toLowerCase() || ""}`;
      return bucket.acceptedTypes.includes(ext);
    });
    setAcceptedFiles((prev) => [...prev, ...validFiles]);
    validFiles.forEach(onFileSelect);
  };

  const removeFile = (fileId: string) => {
    setAcceptedFiles((prev) => prev.filter((f) => f.uid !== fileId));
    onRemove(fileId);
  };

  return (
    <div className="group bg-white rounded-2xl p-6 border border-gray-200 hover:border-blue-400 transition-colors min-h-[200px]">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-xl font-bold text-gray-900 mb-1">{bucket.title}</h3>
          <p className="text-sm text-gray-500">{bucket.description}</p>
          {bucket.enabledPersonas.includes("") || bucket.enabledPersonas.length === 0
            ? (
              <p className="text-xs text-gray-400 mt-1">Accepted formats: {bucket.acceptedTypes.join(", ")}</p>
            )
            : null}
        </div>
        <button
          onClick={() => document.getElementById(`file-input-${bucket.id}`)?.click()}
          className="text-xs text-gray-400 hover:text-gray-600"
        >
          Browse
        </button>
      </div>

      {/* Drop area */}
      <div
        id={`drop-zone-${bucket.id}`}
        className="mt-4 p-4 border-2 dashed border-gray-300 rounded-xl hover:border-blue-500 cursor-pointer transition-colors bg-gray-50"
        onClick={() => document.getElementById(`file-input-${bucket.id}`)?.click()}
      >
        <p className="text-center text-gray-400">
          {acceptedFiles.length > 0
            ? `${acceptedFiles.length} file(s) uploaded`
            : bucket.dropText}
        </p>
      </div>

      {/* File input (hidden) */}
      <input
        type="file"
        multiple
        accept={bucket.acceptedTypes.map((t) => t).join(",")}
        hidden
        id={`file-input-${bucket.id}`}
        onChange={(e) => {
          const files = Array.from(e.target.files || []);
          handleDrop(files);
        }}
      />

      {/* Uploaded files list */}
      {acceptedFiles.length > 0 && (
        <div className="mt-4 small text-gray-600">
          {acceptedFiles.map((file, i) => (
            <div key={file.uid || i} className="flex items-center justify-between mb-1">
              <span className="truncate max-w-xs">{file.name}</span>
              <button
                onClick={() => removeFile(file.uid || String(i))}
                className="text-red-500 hover:underline"
              >
                Remove
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const UploadBucketGrid: React.FC = () => {
  const [uploadedFiles, setUploadedFiles] = useState<Record<string, File[]>>(
    {},
  );

  const handleFileSelect = (file: File) => {
    // Find which bucket this belongs to based on extension
    const ext = `.${file.name.split(".").pop()?.toLowerCase() || ""}`;
    const bucket = buckets.find((b) => b.acceptedTypes.includes(ext));
    if (bucket) {
      setUploadedFiles((prev) => ({
        ...prev,
        [bucket.id]: (prev[bucket.id] || []).concat(file),
      }));
    }
  };

  const handleRemove = (fileId: string) => {
    // Remove from all buckets
    setUploadedFiles((prev) => {
      const newBuckets: Record<string, File[]> = {};
      for (const [bucketId, files] of Object.entries(prev)) {
        newBuckets[bucketId] = files.filter((f) => f.uid !== fileId);
      }
      return newBuckets;
    });
  };

  // Compute which buckets should be enabled based on selected persona
  const selectedPersona = localStorage.getItem("taxpayer_persona");
  const enabledBuckets = buckets.filter((bucket) => {
    if (bucket.enabledPersonas.includes("")) return true; // no persona filter
    return bucket.enabledPersonas.includes(selectedPersona || "");
  });

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-bold text-gray-900 mb-4">
        Document Upload ({enabledBuckets.length}/7 buckets)
      </h2>

      {/* Show only enabled buckets */}
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {enabledBuckets.map((bucket) => (
          <BucketDropZone
            key={bucket.id}
            bucket={bucket}
            onFileSelect={handleFileSelect}
            onRemove={handleRemove}
          />
        ))}
      </div>

      {/* Show disabled buckets info */}
      {enabledBuckets.length < buckets.length && (
        <div className="mt-4 p-4 bg-gray-50 rounded-xl text-sm text-gray-500">
          <p>The following buckets are not shown for your selected persona:</p>
          <ul className="list-disc list-inside mt-2">
            {buckets
              .filter((b) => !enabledBuckets.some((eb) => eb.id === b.id))
              .map((b) => (
                <li key={b.id}>{b.title}</li>
              ))}
            )}
          </ul>
        </div>
      )}

      {/* Proceed button */}
      {enabledBuckets.length > 0 && (
        <button
          onClick={() => {
            // Store uploaded files reference and navigate
            if (typeof window !== "undefined") {
              localStorage.setItem(
                "uploaded_buckets",
                JSON.stringify(
                  Object.fromEntries(
                    Object.entries(uploadedFiles).map(([k, v]) => [k, v.map((f) => ({
                      name: f.name,
                      type: f.type,
                      lastModified: f.lastModified,
                    }))),
                  ),
                ),
              );
              window.location.hash = "#/discrepancies";
            }
          }}
          className="w-full py-3 rounded-border bg-blue-600 text-white font-medium disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={Object.keys(uploadedFiles).length === 0}
        >
          Proceed to Ambiguity Resolution →
        </button>
      )}
    </div>
  );
};
