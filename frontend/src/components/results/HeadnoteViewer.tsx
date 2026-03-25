interface HeadnoteViewerProps {
    content: string | any;
}

export default function HeadnoteViewer({ content }: HeadnoteViewerProps) {
    // Handle both string and object formats
    let displayContent: string = "";
    
    if (typeof content === "string") {
        displayContent = content;
    } else if (typeof content === "object" && content !== null) {
        // If it's an object with sections, format it nicely
        if (content.Facts || content.Issues || content.Held) {
            displayContent = [
                content.Facts && `**Facts:** ${content.Facts}`,
                content.Issues && `**Issues:** ${content.Issues}`,
                content.Held && `**Held:** ${content.Held}`,
            ]
                .filter(Boolean)
                .join("\n\n");
        } else {
            // Fallback: convert entire object to string
            displayContent = JSON.stringify(content, null, 2);
        }
    }
    
    return (
        <div className="rounded-md border border-slate-200 bg-white p-6">
            <div className="whitespace-pre-wrap text-slate-700">{displayContent}</div>
        </div>
    );
}
