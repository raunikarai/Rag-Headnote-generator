"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import UploadDropzone from "@/components/upload/Dropzone";
import ProcessingStepper from "@/components/upload/UploadStepper";
import { uploadDocument } from "@/lib/api/document.api";

const STEPS = [
  "Uploading...",
  "Validation",
  "OCR",
  "Chunking",
  "Retrieval",
  "Generation",
];

export default function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  const handleUpload = async () => {
    if (!selectedFile) return;

    setIsUploading(true);
    setCurrentStep(0);
    setError(null);

    try {
      // Step 0: Uploading
      setCurrentStep(1);
      const response = await uploadDocument(selectedFile);
      
      // Simulate backend processing after upload
      for (let i = 1; i < STEPS.length; i++) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        setCurrentStep(i + 1);
      }

      // Redirect to results page
      console.log(`Redirecting to: /results/${response.id}`);
      router.push(`/results/${response.id}`);

    } catch (err) {
      setError(err instanceof Error ? err.message : "An unexpected error occurred.");
      setIsUploading(false);
      setCurrentStep(0);
    }
  };

  return (
    <div className="flex justify-center">
      <div className="w-full max-w-2xl">
        <div className="rounded-lg border border-slate-200 bg-white p-8 shadow-sm">
          <h2 className="text-xl font-semibold">Upload Document</h2>
          <p className="mt-1 text-sm text-slate-500">
            Upload a PDF, DOC, or DOCX file to start processing.
          </p>

          {error && (
            <div className="mt-4 rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="mt-6">
            {isUploading ? (
              <ProcessingStepper steps={STEPS} currentStep={currentStep} />
            ) : (
              <>
                <UploadDropzone
                  selectedFile={selectedFile}
                  onFileSelect={setSelectedFile}
                />
                <button
                  onClick={handleUpload}
                  disabled={!selectedFile || isUploading}
                  className="mt-4 w-full rounded-md bg-slate-900 px-4 py-2 text-white transition-colors disabled:cursor-not-allowed disabled:bg-slate-400"
                >
                  {isUploading ? "Processing..." : "Upload and Process"}
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
