import React, { useEffect, useState } from 'react';
import { RefreshCw, CheckCircle, XCircle, Clock, PlayCircle } from 'lucide-react';
import { getJobs } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

import JobDetails from './JobDetails';

const Dashboard = ({ refreshTrigger }) => {
    const [jobs, setJobs] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedJob, setSelectedJob] = useState(null);

    const fetchJobs = async () => {
        setLoading(true);
        try {
            const data = await getJobs();
            setJobs(data);
        } catch (error) {
            console.error(error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchJobs();
        const interval = setInterval(fetchJobs, 5000); // Auto-refresh every 5s
        return () => clearInterval(interval);
    }, [refreshTrigger]);

    const getStatusIcon = (status) => {
        switch (status) {
            case 'completed': return <CheckCircle size={18} color="var(--accent-success)" />;
            case 'failed': return <XCircle size={18} color="var(--accent-error)" />;
            case 'processing': return <PlayCircle size={18} color="var(--accent-primary)" />;
            default: return <Clock size={18} color="var(--text-secondary)" />;
        }
    };

    return (
        <>
            <div className="card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                    <h2>Processing Status</h2>
                    <button
                        onClick={fetchJobs}
                        style={{ background: 'transparent', padding: '0.5rem', color: 'var(--text-secondary)' }}
                        title="Refresh"
                    >
                        <RefreshCw size={20} className={loading ? 'spin' : ''} />
                    </button>
                </div>

                <div style={{ overflowX: 'auto' }}>
                    <table>
                        <thead>
                            <tr>
                                <th>Status</th>
                                <th>Filename</th>
                                <th>Submitted</th>
                                <th>Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            {jobs.length === 0 ? (
                                <tr>
                                    <td colSpan="4" style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '2rem' }}>
                                        No jobs found. Upload a file to get started.
                                    </td>
                                </tr>
                            ) : (
                                jobs.map((job) => (
                                    <tr key={job.job_id}>
                                        <td>
                                            <span className={`status-badge status-${job.status}`}>
                                                <span style={{ marginRight: '0.5rem', display: 'flex' }}>{getStatusIcon(job.status)}</span>
                                                {job.status}
                                            </span>
                                        </td>
                                        <td style={{ fontWeight: 500 }}>{job.filename}</td>
                                        <td style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                                            Recently
                                        </td>
                                        <td>
                                            {job.status === 'completed' || job.status === 'failed' ? (
                                                <button
                                                    onClick={() => setSelectedJob(job)}
                                                    style={{
                                                        fontSize: '0.85rem',
                                                        padding: '0.4rem 0.8rem',
                                                        background: 'rgba(56, 189, 248, 0.1)',
                                                        color: 'var(--accent-primary)',
                                                        borderRadius: '4px'
                                                    }}
                                                >
                                                    View Result
                                                </button>
                                            ) : (
                                                <span style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>-</span>
                                            )}
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>
            </div>

            {selectedJob && (
                <JobDetails job={selectedJob} onClose={() => setSelectedJob(null)} />
            )}
        </>
    );
};

export default Dashboard;
