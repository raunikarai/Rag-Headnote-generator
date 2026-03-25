export interface Citation {
    id: string;
    text: string;
    verified: boolean;
}

export interface LegalResult {
    id: string;
    headnote: string;
    structured_headnote?: any;
    irac: any;
    creac: any;
    citations: Citation[] | any;
    metadata?: any;
}
