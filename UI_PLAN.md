# RAG Headnote Generator UI Architecture

To build a professional UI for this system, I recommend using **React** with **Tailwind CSS** or **Streamlit** for rapid prototyping. Below is the recommended structure for a React-based frontend.

## 1. Key Application Screens
- **Dashboard**: Lists recent uploads, their processing status, and QA sampling results.
- **Upload Central**: Drag-and-drop interface for PDF/DOCX files with real-time status updates.
- **Reviewer Workspace (Phase 3)**: A split-pane view showing the original PDF on the left and the AI-generated headnote on the right for approval/editing.
- **Knowledge Explorer (Phase 4)**: A graph-based visualization of linked Statutes, Maxims, and Precedents.
- **Export Center (Phase 5)**: Options to download results in PDF, DOCX, or HTML.

## 2. Recommended Tech Stack
- **Framework**: [Next.js](https://nextjs.org/) (React)
- **Styling**: [Tailwind CSS](https://tailwindcss.com/)
- **State Management**: [TanStack Query](https://tanstack.com/query) (for fetching headnote data)
- **Auth**: [Firebase SDK](https://firebase.google.com/docs/auth) (to match the backend)
- **Icons**: [Lucide React](https://lucide.dev/)

## 3. UI Component Structure
```text
src/
├── components/
│   ├── Layout/          # Navigation, Sidebar
│   ├── Upload/          # File dropzone, progress bar
│   ├── Editor/          # Headnote editor with section tagging
│   ├── StatusBadge/     # "Pending Review", "Approved", "Sampled"
│   └── GraphView/       # Visualization of KG entities
├── hooks/
│   ├── useAuth.ts       # Firebase auth logic
│   └── useHeadnote.ts   # API hooks for /generate and /export
└── pages/
    ├── index.tsx        # Dashboard
    ├── upload.tsx       # Document ingestion
    └── review/[id].tsx  # Reviewer workflow screen
```

## 4. Initial Integration Steps
1. **Firebase Setup**: Configure the React app with the same Firebase Project ID used in `main.py`.
2. **API Client**: Create an Axios instance that automatically attaches the `Authorization: Bearer <ID_TOKEN>` header to every request.
3. **Polling/Websockets**: Since headnote generation (OCR + Embedding) can take 10-30 seconds, implement a loading state or use long-polling on the `sha256` status.

Would you like me to generate a **Streamlit** prototype (Python-based, very fast to build) or provide the **Next.js** boilerplate code?
