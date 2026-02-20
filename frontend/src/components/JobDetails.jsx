import React from 'react';
import { X, FileText, Activity, AlertTriangle, CheckCircle } from 'lucide-react';

const JobDetails = ({ job, onClose }) => {
    if (!job) return null;

    const result = job.result || {};

    return (
        <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(15, 23, 42, 0.75)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            backdropFilter: 'blur(4px)'
        }} onClick={onClose}>
            <div
                className="card"
                style={{
                    width: '90%',
                    maxWidth: '600px',
                    maxHeight: '85vh',
                    overflowY: 'auto',
                    position: 'relative',
                    padding: '0'
                }}
                onClick={e => e.stopPropagation()}
            >
                <div style={{
                    padding: '1.5rem',
                    borderBottom: '1px solid var(--border-color)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    position: 'sticky',
                    top: 0,
                    background: 'var(--bg-card)',
                    zIndex: 10
                }}>
                    <h2 style={{ fontSize: '1.25rem', margin: 0 }}>Analysis Results</h2>
                    <button
                        onClick={onClose}
                        style={{
                            background: 'transparent',
                            padding: '0.5rem',
                            color: 'var(--text-secondary)'
                        }}
                    >
                        <X size={24} />
                    </button>
                </div>

                <div style={{ padding: '1.5rem' }}>
                    <div style={{ marginBottom: '2rem' }}>
                        <h3 style={{ fontSize: '1rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <Activity size={18} /> Sentiment Analysis
                        </h3>

                        <div style={{
                            display: 'flex',
                            gap: '1rem',
                            marginTop: '1rem',
                            background: 'rgba(30, 41, 59, 0.5)',
                            padding: '1rem',
                            borderRadius: 'var(--radius-md)'
                        }}>
                            <div style={{ flex: 1 }}>
                                <span style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Label</span>
                                <div style={{
                                    marginTop: '0.25rem',
                                    fontSize: '1.1rem',
                                    fontWeight: 600,
                                    color: result.sentiment_label === 'POSITIVE' ? 'var(--accent-success)' :
                                        result.sentiment_label === 'NEGATIVE' ? 'var(--accent-error)' : 'var(--text-primary)'
                                }}>
                                    {result.sentiment_label || 'N/A'}
                                </div>
                            </div>
                            <div style={{ flex: 1 }}>
                                <span style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Confidence Score</span>
                                <div style={{ marginTop: '0.25rem', fontSize: '1.1rem', fontWeight: 600 }}>
                                    {result.sentiment_score ? (result.sentiment_score * 100).toFixed(1) : '0.0'}%
                                </div>
                            </div>
                        </div>
                    </div>

                    <div style={{ marginBottom: '2rem' }}>
                        <h3 style={{ fontSize: '1rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <FileText size={18} /> Transcription
                        </h3>
                        <div style={{
                            marginTop: '1rem',
                            padding: '1rem',
                            background: 'rgba(15, 23, 42, 0.5)',
                            borderRadius: 'var(--radius-sm)',
                            minHeight: '100px',
                            border: '1px solid var(--border-color)',
                            lineHeight: '1.6',
                            whiteSpace: 'pre-wrap'
                        }}>
                            {result.transcription || 'No transcription available.'}
                        </div>
                    </div>

                    {(job.error || result.error) && (
                        <div style={{
                            padding: '1rem',
                            background: 'rgba(248, 113, 113, 0.1)',
                            border: '1px solid rgba(248, 113, 113, 0.2)',
                            borderRadius: 'var(--radius-sm)',
                            display: 'flex',
                            gap: '0.75rem',
                            alignItems: 'start'
                        }}>
                            <AlertTriangle size={20} color="var(--accent-error)" style={{ marginTop: '2px' }} />
                            <div>
                                <strong style={{ color: 'var(--accent-error)', display: 'block', marginBottom: '0.25rem' }}>Processing Error</strong>
                                <span style={{ fontSize: '0.9rem', color: 'var(--text-primary)' }}>{job.error || result.error}</span>
                            </div>
                        </div>
                    )}

                    {!result.error && !result.transcription && !result.sentiment_label && (
                        <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                            Result data is incomplete or unavailable.
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default JobDetails;
