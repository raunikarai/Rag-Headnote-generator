import { apiClient } from "./client";
import { LegalResult } from "@/types/results.types";

export const fetchResult = async (id: string): Promise<LegalResult> => {
  try {
    const response = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"}/results/${id}`,
      {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      }
    );

    if (!response.ok) {
      throw new Error(`Failed to fetch result: ${response.statusText}`);
    }

    return response.json();
  } catch (error) {
    console.error("Error fetching result:", error);
    throw error;
  }
};
