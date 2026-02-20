import React, { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, Activity, History, Trash2, Download, ChevronDown, ChevronUp, Clock, Calendar, CheckCircle, Zap, AlertCircle } from 'lucide-react';

const Recorder = () => {
    const [activeTab, setActiveTab] = useState('live'); // 'live' or 'history'
    const [isRecording, setIsRecording] = useState(false);
    const [transcriptions, setTranscriptions] = useState([]);
    const [history, setHistory] = useState(() => {
        const saved = localStorage.getItem('audio_pipe_history');
        return saved ? JSON.parse(saved) : [];
    });
    const [expandedSession, setExpandedSession] = useState(null);
    const [status, setStatus] = useState('Ready');

    const socketRef = useRef(null);
    const audioContextRef = useRef(null);
    const processorRef = useRef(null);
    const streamRef = useRef(null);
    const clientId = useRef(crypto.randomUUID());
    const scrollRef = useRef(null);
    const isRecordingRef = useRef(false);

    useEffect(() => {
        isRecordingRef.current = isRecording;
    }, [isRecording]);

    useEffect(() => {
        localStorage.setItem('audio_pipe_history', JSON.stringify(history));
    }, [history]);

    useEffect(() => {
        if (scrollRef.current && isRecording) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [transcriptions, isRecording]);

    useEffect(() => {
        return () => stopRecording();
    }, []);

    const startRecording = async () => {
        try {
            setTranscriptions([]);
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            streamRef.current = stream;

            socketRef.current = new WebSocket(`ws://localhost:8000/ws/audio/${clientId.current}`);

            socketRef.current.onopen = () => {
                setStatus('Active');
                setIsRecording(true);
            };

            socketRef.current.onmessage = (event) => {
                const response = JSON.parse(event.data);
                if (response.type === 'status') {
                    setStatus('Analyzing...');
                } else if (response.type === 'result') {
                    setTranscriptions(prev => [...prev, response.data]);
                    setStatus('Listening...');
                }
            };

            socketRef.current.onerror = (error) => {
                console.error("WS Error:", error);
                setStatus('Connection Error');
            };

            socketRef.current.onclose = () => {
                setIsRecording(false);
                setStatus('Ready');
            };

            processAudio(stream);

        } catch (err) {
            console.error("Mic access error:", err);
            setStatus('Mic Access Denied');
        }
    };

    const processAudio = (stream) => {
        audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
        const source = audioContextRef.current.createMediaStreamSource(stream);
        processorRef.current = audioContextRef.current.createScriptProcessor(4096, 1, 1);

        source.connect(processorRef.current);
        processorRef.current.connect(audioContextRef.current.destination);

        processorRef.current.onaudioprocess = (e) => {
            if (!isRecordingRef.current) return;
            const inputData = e.inputBuffer.getChannelData(0);
            const pcmData = new Int16Array(inputData.length);
            for (let i = 0; i < inputData.length; i++) {
                const s = Math.max(-1, Math.min(1, inputData[i]));
                pcmData[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
            }
            if (socketRef.current?.readyState === WebSocket.OPEN) {
                socketRef.current.send(pcmData.buffer);
            }
        };
    };

    const stopRecording = () => {
        if (isRecording && transcriptions.length > 0) {
            const session = {
                id: crypto.randomUUID(),
                timestamp: new Date().toISOString(),
                segments: transcriptions,
                totalSegments: transcriptions.length,
                sentimentSummary: calculateSentimentSummary(transcriptions)
            };
            setHistory(prev => [session, ...prev]);
        }

        setIsRecording(false);
        setStatus('Ready');

        if (processorRef.current) processorRef.current.disconnect();
        if (audioContextRef.current) audioContextRef.current.close();
        if (streamRef.current) streamRef.current.getTracks().forEach(t => t.stop());
        if (socketRef.current) socketRef.current.close();
    };

    const calculateSentimentSummary = (segments) => {
        const counts = segments.reduce((acc, s) => {
            acc[s.sentiment_label] = (acc[s.sentiment_label] || 0) + 1;
            return acc;
        }, {});
        return Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0];
    };

    const downloadSessionJSON = (session) => {
        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(session, null, 2));
        const downloadAnchorNode = document.createElement('a');
        downloadAnchorNode.setAttribute("href", dataStr);
        downloadAnchorNode.setAttribute("download", `session_${session.id.slice(0, 8)}.json`);
        document.body.appendChild(downloadAnchorNode);
        downloadAnchorNode.click();
        downloadAnchorNode.remove();
    };

    const renderTranscriptionSegment = (t, idx) => {
        const isError = !!t.error;
        return (
            <div key={idx} className="glass-card" style={{
                padding: '1rem',
                marginBottom: '0.75rem',
                borderLeft: `4px solid ${isError ? '#ef4444' : (t.sentiment_label === 'POSITIVE' ? '#10b981' : t.sentiment_label === 'NEGATIVE' ? '#ef4444' : '#64748b')}`,
                animation: 'slideUp 0.3s ease-out forwards',
                background: isError ? 'rgba(239, 68, 68, 0.1)' : 'rgba(30, 41, 59, 0.4)',
                backdropFilter: 'blur(8px)',
                borderRadius: '12px'
            }}>
                {isError ? (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#ef4444' }}>
                        <AlertCircle size={16} />
                        <p style={{ margin: 0, fontSize: '0.9rem', fontWeight: 500 }}>Segment Error: {t.error}</p>
                    </div>
                ) : (
                    <>
                        <p style={{ margin: '0 0 0.5rem 0', color: 'var(--text-primary)', fontSize: '1rem', lineHeight: '1.5' }}>
                            {t.transcription}
                        </p>
                        <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
                            <span style={{
                                fontSize: '0.75rem',
                                fontWeight: 600,
                                color: t.sentiment_label === 'POSITIVE' ? '#10b981' : t.sentiment_label === 'NEGATIVE' ? '#ef4444' : 'var(--text-secondary)',
                                textTransform: 'uppercase',
                                letterSpacing: '0.05em'
                            }}>
                                {t.sentiment_label}
                            </span>
                            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                Confidence: {t.sentiment_score ? (t.sentiment_score * 100).toFixed(0) : 0}%
                            </span>
                        </div>
                    </>
                )}
            </div>
        );
    };

    return (
        <div className="card" style={{ padding: '0', overflow: 'hidden', minHeight: '500px', display: 'flex', flexDirection: 'column' }}>
            {/* Header Tabs */}
            <div style={{
                display: 'flex',
                borderBottom: '1px solid rgba(255,255,255,0.06)',
                background: 'rgba(15, 23, 42, 0.4)'
            }}>
                <button
                    onClick={() => setActiveTab('live')}
                    style={{
                        flex: 1, padding: '1.25rem', border: 'none', background: 'none', color: activeTab === 'live' ? 'var(--accent-primary)' : 'var(--text-secondary)',
                        fontWeight: 600, cursor: 'pointer', transition: 'all 0.2s', borderBottom: activeTab === 'live' ? '2px solid var(--accent-primary)' : '2px solid transparent',
                        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem'
                    }}
                >
                    <Activity size={18} /> LIVE SESSION
                </button>
                <button
                    onClick={() => setActiveTab('history')}
                    style={{
                        flex: 1, padding: '1.25rem', border: 'none', background: 'none', color: activeTab === 'history' ? 'var(--accent-primary)' : 'var(--text-secondary)',
                        fontWeight: 600, cursor: 'pointer', transition: 'all 0.2s', borderBottom: activeTab === 'history' ? '2px solid var(--accent-primary)' : '2px solid transparent',
                        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem'
                    }}
                >
                    <History size={18} /> HISTORY ({history.length})
                </button>
            </div>

            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                {activeTab === 'live' ? (
                    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', padding: '1.5rem' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                                <div style={{
                                    width: '10px', height: '10px', borderRadius: '50%', background: isRecording ? '#ef4444' : '#64748b',
                                    boxShadow: isRecording ? '0 0 12px #ef4444' : 'none',
                                    animation: isRecording ? 'pulse 1.5s infinite' : 'none'
                                }} />
                                <span style={{ fontWeight: 600, fontSize: '0.9rem' }}>{status.toUpperCase()}</span>
                            </div>
                            {isRecording && (
                                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                    <Zap size={14} color="#f59e0b" />
                                    <span>{transcriptions.length} SEGMENTS DETECTED</span>
                                </div>
                            )}
                        </div>

                        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
                            <button
                                onClick={isRecording ? stopRecording : startRecording}
                                style={{
                                    width: '80px', height: '80px', borderRadius: '50%', border: 'none', cursor: 'pointer',
                                    background: isRecording ? 'linear-gradient(135deg, #ef4444, #991b1b)' : 'linear-gradient(135deg, #3b82f6, #1d4ed8)',
                                    display: 'inline-flex', alignItems: 'center', justifyContent: 'center', color: 'white',
                                    boxShadow: isRecording ? '0 8px 30px rgba(239, 68, 68, 0.3)' : '0 8px 30px rgba(59, 130, 246, 0.3)',
                                    transition: 'transform 0.2s active', transform: 'scale(1)'
                                }}
                                onMouseDown={(e) => e.currentTarget.style.transform = 'scale(0.95)'}
                                onMouseUp={(e) => e.currentTarget.style.transform = 'scale(1)'}
                            >
                                {isRecording ? <MicOff size={32} /> : <Mic size={32} />}
                            </button>
                            <p style={{ marginTop: '1rem', fontWeight: 500, opacity: 0.8 }}>
                                {isRecording ? 'TAP TO STOP' : 'TAP TO START RECORDING'}
                            </p>
                        </div>

                        <div ref={scrollRef} style={{ flex: 1, overflowY: 'auto', paddingRight: '0.5rem' }}>
                            {transcriptions.length === 0 ? (
                                <div style={{ textAlign: 'center', padding: '3rem', opacity: 0.4 }}>
                                    <Activity size={48} style={{ marginBottom: '1rem' }} />
                                    <p>Ready for audio input...</p>
                                </div>
                            ) : (
                                transcriptions.map((t, i) => renderTranscriptionSegment(t, i))
                            )}
                        </div>
                    </div>
                ) : (
                    <div style={{ flex: 1, overflowY: 'auto', padding: '1.5rem' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                            <h3 style={{ fontSize: '1.1rem', margin: 0 }}>Previous Sessions</h3>
                            {history.length > 0 && (
                                <button
                                    onClick={() => confirm('Wipe history?') && setHistory([])}
                                    style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem' }}
                                >
                                    <Trash2 size={14} /> CLEAR ALL
                                </button>
                            )}
                        </div>

                        {history.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '4rem', opacity: 0.4 }}>
                                <History size={48} style={{ marginBottom: '1.5rem' }} />
                                <p>No sessions recorded yet.</p>
                            </div>
                        ) : (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                                {history.map((session) => (
                                    <div key={session.id} style={{
                                        background: 'rgba(30, 41, 59, 0.5)', borderRadius: '16px', overflow: 'hidden',
                                        border: '1px solid rgba(255,255,255,0.06)'
                                    }}>
                                        <div
                                            onClick={() => setExpandedSession(expandedSession === session.id ? null : session.id)}
                                            style={{ padding: '1.25rem', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}
                                        >
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                                <div style={{
                                                    padding: '0.6rem', borderRadius: '12px', background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6'
                                                }}>
                                                    <Calendar size={20} />
                                                </div>
                                                <div>
                                                    <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>
                                                        {new Date(session.timestamp).toLocaleDateString()} at {new Date(session.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                                    </div>
                                                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.8rem', marginTop: '0.2rem' }}>
                                                        <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}><Clock size={12} /> {session.totalSegments} segments</span>
                                                        <span style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}><CheckCircle size={12} /> {session.sentimentSummary}</span>
                                                    </div>
                                                </div>
                                            </div>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                                <button
                                                    onClick={(e) => { e.stopPropagation(); downloadSessionJSON(session); }}
                                                    style={{ background: 'none', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '0.5rem', borderRadius: '8px' }}
                                                    title="Export JSON"
                                                >
                                                    <Download size={18} />
                                                </button>
                                                {expandedSession === session.id ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
                                            </div>
                                        </div>

                                        {expandedSession === session.id && (
                                            <div style={{ padding: '0 1.25rem 1.25rem 1.25rem', borderTop: '1px solid rgba(255,255,255,0.04)', paddingTop: '1.25rem', maxHeight: '400px', overflowY: 'auto' }}>
                                                {session.segments.map((seg, i) => renderTranscriptionSegment(seg, i))}
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>

            <style>{`
                @keyframes pulse {
                    0% { transform: scale(1); opacity: 1; }
                    50% { transform: scale(1.1); opacity: 0.7; }
                    100% { transform: scale(1); opacity: 1; }
                }
                @keyframes slideUp {
                    from { transform: translateY(10px); opacity: 0; }
                    to { transform: translateY(0); opacity: 1; }
                }
                ::-webkit-scrollbar { width: 6px; }
                ::-webkit-scrollbar-track { background: transparent; }
                ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); borderRadius: 10px; }
                ::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.2); }
            `}</style>
        </div>
    );
};

export default Recorder;
