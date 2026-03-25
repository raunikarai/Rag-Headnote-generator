"use client";

import { use, useState, useEffect } from "react";
import ResultsSidebar from "@/components/results/ResultsSidebar";
import ResultTabs from "@/components/results/ResultTabs";
import { fetchResult } from "@/lib/api/results.api";
import { LegalResult } from "@/types/results.types";

export default function ResultsPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const [data, setData] = useState<LegalResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeSection, setActiveSection] = useState("headnote");

  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        const result = await fetchResult(id);
        setData(result);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load result");
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [id]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-screen">
        <p>Loading results...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex justify-center items-center h-screen">
        <div className="text-red-600">Error: {error}</div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex justify-center items-center h-screen">
        <p>No data available</p>
      </div>
    );
  }

  return (
    <div className="flex h-full">
      <ResultsSidebar onSelectSection={setActiveSection} />
      <div className="flex-1 p-8">
        <h2 className="text-2xl font-bold">Generated Headnote</h2>
        <p className="text-sm text-slate-500">Case ID: {id}</p>
        <div className="mt-6">
          <ResultTabs data={data} />
        </div>
      </div>
    </div>
  );
}
