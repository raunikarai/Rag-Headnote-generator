"use client";

interface ResultsSidebarProps {
    onSelectSection: (section: string) => void;
}

const sections = [
    { id: "headnote", label: "Headnote" },
    { id: "facts", label: "Facts" },
    { id: "issues", label: "Issues" },
    { id: "held", label: "Held" },
    { id: "irac", label: "IRAC" },
    { id: "creac", label: "CREAC" },
    { id: "citations", label: "Citations" },
];

export default function ResultsSidebar({ onSelectSection }: ResultsSidebarProps) {
    return (
        <aside className="w-64 shrink-0 border-r border-slate-200 bg-slate-50 p-4">
            <nav className="flex flex-col space-y-2">
                {sections.map((section) => (
                    <button
                        key={section.id}
                        onClick={() => onSelectSection(section.id)}
                        className="rounded-md px-4 py-2 text-left text-sm font-medium text-slate-700 hover:bg-slate-200 focus:outline-none focus:ring-2 focus:ring-slate-500"
                    >
                        {section.label}
                    </button>
                ))}
            </nav>
        </aside>
    );
}
