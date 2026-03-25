import { Citation } from "@/types/results.types";

interface CitationPanelProps {
  citations: Citation[] | any;
}

export default function CitationPanel({ citations }: CitationPanelProps) {
  // Handle multiple formats from backend
  let citationList: Citation[] = [];
  let summary: any = null;
  
  if (Array.isArray(citations)) {
    citationList = citations;
  } else if (typeof citations === "object" && citations !== null) {
    // Format 1: {statutes: [...], precedents: [...], summary: {...}}
    if (citations.statutes || citations.precedents) {
      const statutes = (citations.statutes || []).map((s: any, idx: number) => ({
        id: `statute-${idx}`,
        text: typeof s === "string" ? s : s.citation || JSON.stringify(s),
        verified: typeof s === "object" ? s.verified : true,
      }));
      const precedents = (citations.precedents || []).map((p: any, idx: number) => ({
        id: `precedent-${idx}`,
        text: typeof p === "string" ? p : p.citation || JSON.stringify(p),
        verified: typeof p === "object" ? p.verified : true,
      }));
      citationList = [...statutes, ...precedents];
      summary = citations.summary;
    }
    // Format 2: {verified: [...], missing: [...]}
    else if (citations.verified || citations.missing) {
      citationList = [
        ...(citations.verified || []).map((text: string, idx: number) => ({
          id: `verified-${idx}`,
          text,
          verified: true,
        })),
        ...(citations.missing || []).map((text: string, idx: number) => ({
          id: `missing-${idx}`,
          text,
          verified: false,
        })),
      ];
    }
  }

  if (!citationList.length) {
    return <div className="text-slate-500 p-4">No citation data available</div>;
  }

  const verified = citationList.filter((c) => c.verified);
  const missing = citationList.filter((c) => !c.verified);
  const coverage = citationList.length ? (verified.length / citationList.length) * 100 : 0;

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium">Citation Coverage</h3>
        <div className="mt-2 h-4 w-full rounded-full bg-slate-200">
          <div
            className="h-4 rounded-full bg-green-500"
            style={{ width: `${coverage}%` }}
          ></div>
        </div>
        <p className="mt-1 text-sm text-slate-500">
          {coverage.toFixed(2)}% Verified ({verified.length}/{citationList.length})
        </p>
      </div>

      <div>
        <h3 className="text-lg font-medium text-green-700">Verified Citations ({verified.length})</h3>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {verified.map((c, idx) => (
            <li key={c.id || idx} className="text-sm text-slate-700">
              {c.text}
            </li>
          ))}
        </ul>
      </div>

      <div>
        <h3 className="text-lg font-medium text-red-700">Unverified Citations ({missing.length})</h3>
        {missing.length === 0 ? (
          <p className="mt-2 text-sm text-slate-500">All citations verified!</p>
        ) : (
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {missing.map((c, idx) => (
              <li key={c.id || idx} className="text-sm text-slate-700">
                {c.text}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
