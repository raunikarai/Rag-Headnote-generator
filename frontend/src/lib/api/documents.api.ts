import { apiClient } from './client';

export interface Document {
  id: number;
  file_name: string;
  status: 'pending_review' | 'approved' | 'rejected' | 'revision_needed';
  created_at: string;
  updated_at: string;
}

export interface DocumentsResponse {
  status: string;
  count: number;
  documents: Document[];
}

export async function fetchDocuments(limit: number = 50, offset: number = 0): Promise<DocumentsResponse> {
  try {
    const response = await fetch(
      `${process.env.NEXT_PUBLIC_API_URL}/documents?limit=${limit}&offset=${offset}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      }
    );

    if (!response.ok) {
      throw new Error(`Failed to fetch documents: ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Error fetching documents:', error);
    throw error;
  }
}
