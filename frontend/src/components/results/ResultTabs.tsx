"use client";

import { useState } from "react";
import HeadnoteViewer from "./HeadnoteViewer";
import CitationPanel from "./CitationPanel";
import { LegalResult } from "@/types/results.types";

interface ResultTabsProps {
  data: LegalResult;
}

export default function ResultTabs({ data }: ResultTabsProps) {
  const [activeTab, setActiveTab] = useState("headnote");

  const renderContent = () => {
    switch (activeTab) {
      case "headnote":
        // Pass headnote which could be string or object
        return <HeadnoteViewer content={data.headnote || data.structured_headnote || "No headnote available"} />;
      case "irac":
        return <HeadnoteViewer content={data.irac || "No IRAC data available"} />;
      case "creac":
        return <HeadnoteViewer content={data.creac || "No CREAC data available"} />;
      case "citations":
        return <CitationPanel citations={data.citations} />;
      default:
        return <div className="p-4 text-slate-500">{`Content for ${activeTab} not available`}</div>;
    }
  };

  return (
    <div>
      <div className="border-b border-slate-200">
        <nav className="-mb-px flex space-x-8" aria-label="Tabs">
          <button
            onClick={() => setActiveTab("headnote")}
            className={`${
              activeTab === "headnote"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-700"
            } whitespace-nowrap border-b-2 px-1 py-4 text-sm font-medium`}
          >
            Headnote
          </button>
          <button
            onClick={() => setActiveTab("irac")}
            className={`${
              activeTab === "irac"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-700"
            } whitespace-nowrap border-b-2 px-1 py-4 text-sm font-medium`}
          >
            IRAC
          </button>
          <button
            onClick={() => setActiveTab("creac")}
            className={`${
              activeTab === "creac"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-700"
            } whitespace-nowrap border-b-2 px-1 py-4 text-sm font-medium`}
          >
            CREAC
          </button>
          <button
            onClick={() => setActiveTab("citations")}
            className={`${
              activeTab === "citations"
                ? "border-slate-900 text-slate-900"
                : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-700"
            } whitespace-nowrap border-b-2 px-1 py-4 text-sm font-medium`}
          >
            Citations
          </button>
        </nav>
      </div>
      <div className="mt-4">{renderContent()}</div>
    </div>
  );
}
