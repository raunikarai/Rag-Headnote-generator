"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";

interface UploadDropzoneProps {
  selectedFile: File | null;
  onFileSelect: (file: File | null) => void;
}

export default function UploadDropzone({
  selectedFile,
  onFileSelect,
}: UploadDropzoneProps) {
  const [isHover, setIsHover] = useState(false);

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileSelect(acceptedFiles[0]);
      }
      setIsHover(false);
    },
    [onFileSelect]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/msword": [".doc"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [
        ".docx",
      ],
    },
    multiple: false,
    onDragEnter: () => setIsHover(true),
    onDragLeave: () => setIsHover(false),
  });

  return (
    <div
      {...getRootProps()}
      className={`flex h-48 cursor-pointer flex-col items-center justify-center rounded-md border-2 border-dashed transition-colors ${
        isDragActive || isHover
          ? "border-slate-900 bg-slate-100"
          : "border-slate-300 bg-slate-50"
      }`}
    >
      <input {...getInputProps()} />
      {selectedFile ? (
        <p className="text-slate-700">{selectedFile.name}</p>
      ) : (
        <p className="text-slate-500">
          Drag & drop a file here, or click to select a file
        </p>
      )}
    </div>
  );
}
