import React, { useState, useRef } from 'react';
import { Upload, X, FileAudio, CheckCircle, AlertCircle } from 'lucide-react';
import { uploadFile } from '../services/api';

const UploadComponent = ({ onUploadSuccess }) => {
    const [dragActive, setDragActive] = useState(false);
    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [progress, setProgress] = useState(0);
    const [error, setError] = useState(null);
    const inputRef = useRef(null);

    const handleDrag = (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true);
        } else if (e.type === "dragleave") {
            setDragActive(false);
        }
    };

    const handleDrop = (e) => {
        e.preventDefault();
        e.stopPropagation();
        setDragActive(false);
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFile(e.dataTransfer.files[0]);
        }
    };

    const handleChange = (e) => {
        e.preventDefault();
        if (e.target.files && e.target.files[0]) {
            handleFile(e.target.files[0]);
        }
    };

    const handleFile = (file) => {
        if (file.type === "audio/mpeg" || file.name.endsWith('.mp3')) {
            setFile(file);
            setError(null);
        } else {
            setError("Please upload an MP3 file.");
        }
    };

    const handleUpload = async () => {
        if (!file) return;

        setUploading(true);
        setProgress(0);
        setError(null);

        try {
            await uploadFile(file, (event) => {
                setProgress(Math.round((100 * event.loaded) / event.total));
            });
            setFile(null);
            if (onUploadSuccess) onUploadSuccess();
        } catch (err) {
            setError("Upload failed. Please try again.");
        } finally {
            setUploading(false);
        }
    };

    return (
        <div className="card">
            <h2>Upload Audio</h2>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
                Upload your MP3 file to start the processing pipeline.
            </p>

            <div
                className={`upload-zone ${dragActive ? 'dragging' : ''}`}
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                onClick={() => inputRef.current?.click()}
            >
                <input
                    ref={inputRef}
                    type="file"
                    accept=".mp3,audio/mpeg"
                    onChange={handleChange}
                    style={{ display: 'none' }}
                />

                {!file ? (
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
                        <Upload size={48} color="var(--accent-primary)" />
                        <div>
                            <p style={{ fontSize: '1.1rem', fontWeight: 500, margin: 0 }}>
                                Click to upload or drag and drop
                            </p>
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', margin: '0.5rem 0 0' }}>
                                MP3 files only (max 10MB)
                            </p>
                        </div>
                    </div>
                ) : (
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '1rem' }}>
                        <FileAudio size={40} color="var(--accent-secondary)" />
                        <div style={{ textAlign: 'left' }}>
                            <p style={{ margin: 0, fontWeight: 500 }}>{file.name}</p>
                            <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                                {(file.size / (1024 * 1024)).toFixed(2)} MB
                            </p>
                        </div>
                        <button
                            onClick={(e) => { e.stopPropagation(); setFile(null); }}
                            style={{ padding: '0.5rem', background: 'transparent', color: 'var(--text-secondary)' }}
                        >
                            <X size={20} />
                        </button>
                    </div>
                )}
            </div>

            {error && (
                <div style={{ marginTop: '1rem', color: 'var(--accent-error)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <AlertCircle size={18} />
                    {error}
                </div>
            )}

            {file && !uploading && (
                <button
                    className="btn-primary"
                    style={{ width: '100%', marginTop: '1.5rem' }}
                    onClick={handleUpload}
                >
                    Start Processing
                </button>
            )}

            {uploading && (
                <div style={{ marginTop: '1.5rem' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                        <span style={{ fontSize: '0.9rem' }}>Uploading...</span>
                        <span style={{ fontSize: '0.9rem' }}>{progress}%</span>
                    </div>
                    <div style={{ height: '6px', background: 'var(--bg-primary)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{
                            height: '100%',
                            width: `${progress}%`,
                            background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-success))',
                            transition: 'width 0.2s'
                        }} />
                    </div>
                </div>
            )}
        </div>
    );
};

export default UploadComponent;
