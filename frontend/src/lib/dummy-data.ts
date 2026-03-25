import { LegalResult } from "@/types/results.types";

export const DUMMY_RESULT_DATA: LegalResult = {
    id: "123",
    headnote: "This is a sample headnote. It provides a concise summary of the key legal points and rulings in the document. The court held that the defendant was liable for damages due to negligence. The principles of vicarious liability were applied.",
    irac: {},
    creac: {},
    citations: [
        { id: "c1", text: "Smith v. Jones, (2020) 1 SCR 123", verified: true },
        { id: "c2", text: "R. v. Brown, [2018] 2 S.C.R. 456", verified: true },
        { id: "c3", text: "Fake v. Case, (2021) 99 ABC 999", verified: false },
        { id: "c4", text: "Doe v. Roe, (2019) 5 SCC 789", verified: true },
    ],
};
