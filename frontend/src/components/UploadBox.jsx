import { useCallback } from "react";
import { useDropzone } from "react-dropzone";

function UploadBox({ file, onFileSelected, disabled = false }) {
  const onDrop = useCallback(
    (acceptedFiles) => {
      if (acceptedFiles.length > 0) {
        onFileSelected(acceptedFiles[0]);
      }
    },
    [onFileSelected],
  );

  const { getRootProps, getInputProps, isDragActive, fileRejections } = useDropzone({
    onDrop,
    multiple: false,
    disabled,
    accept: {
      "application/pdf": [".pdf"],
    },
  });

  const rejectionMessage =
    fileRejections[0]?.errors[0]?.message || "Only PDF files are accepted.";

  return (
    <div className="upload-box-wrapper">
      <div
        {...getRootProps()}
        className={isDragActive ? "upload-box active" : "upload-box"}
        aria-disabled={disabled}
      >
        <input {...getInputProps()} />
        <div className="upload-icon">PDF</div>
        <div className="upload-copy">
          <h3>{isDragActive ? "Drop the report here" : "Drag and drop a BRSR PDF"}</h3>
          <p>Or click to browse from your device.</p>
        </div>
      </div>

      <div className="file-meta">
        <span className="meta-label">Selected file</span>
        <strong>{file ? file.name : "No file chosen yet"}</strong>
      </div>

      {fileRejections.length > 0 ? <p className="status-banner error">{rejectionMessage}</p> : null}
    </div>
  );
}

export default UploadBox;
