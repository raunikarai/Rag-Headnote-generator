interface ProcessingStepperProps {
  steps: string[];
  currentStep: number;
}

export default function ProcessingStepper({
  steps,
  currentStep,
}: ProcessingStepperProps) {
  return (
    <div className="space-y-4">
      {steps.map((step, index) => (
        <div key={step} className="flex items-center">
          <div
            className={`flex h-8 w-8 items-center justify-center rounded-full text-white ${
              index < currentStep
                ? "bg-green-500"
                : index === currentStep
                ? "bg-blue-500 animate-pulse"
                : "bg-slate-300"
            }`}
          >
            {index < currentStep ? "✓" : index + 1}
          </div>
          <p
            className={`ml-4 text-sm font-medium ${
              index < currentStep ? "text-slate-900" : "text-slate-500"
            }`}
          >
            {step}
          </p>
        </div>
      ))}
    </div>
  );
}
