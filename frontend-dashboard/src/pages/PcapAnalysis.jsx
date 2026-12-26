import { useState, useRef, useEffect } from 'react';
import { UploadCloud, CheckCircle, AlertTriangle, Cpu, Globe, Clock } from 'lucide-react';
import { API_URL } from '../services/api';
import { getBadgeStyle, formatPredictionLabel } from '../utils/predictionColors';

function formatDuration(seconds) {
    if (seconds == null || Number.isNaN(seconds) || seconds < 0) return 'Đang tính...';
    const s = Math.max(0, Math.round(seconds));
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${m}p ${String(rem).padStart(2, '0')}s`;
}

export default function PcapAnalysis() {
    const [file, setFile] = useState(null);
    const [isLoading, setIsLoading] = useState(false);
    const [progress, setProgress] = useState(0);
    const [stageText, setStageText] = useState('');
    const [etaSeconds, setEtaSeconds] = useState(null);
    const [elapsedSeconds, setElapsedSeconds] = useState(0);
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const pollRef = useRef(null);

    useEffect(() => {
        return () => {
            if (pollRef.current) clearInterval(pollRef.current);
        };
    }, []);

    const stopPolling = () => {
        if (pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
        }
    };

    const handleFileChange = (e) => {
        if (e.target.files && e.target.files[0]) {
            stopPolling();
            setFile(e.target.files[0]);
            setResult(null);
            setError(null);
            setProgress(0);
            setStageText('');
            setEtaSeconds(null);
            setElapsedSeconds(0);
        }
    };

    const handleUpload = async () => {
        if (!file) return;
        stopPolling();
        setIsLoading(true);
        setResult(null);
        setError(null);
        setProgress(2);
        setStageText('Đang tải tệp PCAP lên máy chủ...');
        setEtaSeconds(null);
        setElapsedSeconds(0);

        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch(`${API_URL}/pcap/upload-async`, {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            if (!res.ok) {
                setError(data.detail || 'Lỗi khi tải tệp PCAP lên máy chủ');
                setIsLoading(false);
                return;
            }

            const { job_id } = data;
            setProgress(5);
            setStageText('Đã tải tệp xong. Đang bắt đầu phân tích...');

            pollRef.current = setInterval(async () => {
                try {
                    const pRes = await fetch(`${API_URL}/pcap/progress/${job_id}`);
                    if (!pRes.ok) {
                        stopPolling();
                        setError('Mất kết nối tới tiến trình phân tích trên máy chủ.');
                        setIsLoading(false);
                        return;
                    }
                    const job = await pRes.json();
                    setProgress(job.progress ?? 0);
                    setStageText(job.stage || 'Đang phân tích...');
                    setEtaSeconds(job.eta_seconds ?? null);
                    setElapsedSeconds(job.elapsed_seconds ?? 0);

                    if (job.status === 'done') {
                        stopPolling();
                        setProgress(100);
                        setResult(job.result);
                        setIsLoading(false);
                    } else if (job.status === 'error') {
                        stopPolling();
                        setError(job.error || 'Lỗi khi phân tích tệp PCAP');
                        setIsLoading(false);
                    }
                } catch (pollErr) {
                    stopPolling();
                    setError('Không thể cập nhật tiến trình: ' + pollErr.message);
                    setIsLoading(false);
                }
            }, 350);
        } catch (err) {
            setError('Không thể kết nối đến máy chủ: ' + err.message);
            setIsLoading(false);
        }
    };

    return (
        <div style={{ color: '#f8fafc' }}>
            <h2 style={{ fontSize: '24px', fontWeight: 'bold', marginBottom: '8px' }}>
                Phân Tích Tệp PCAP / PCAPNG
            </h2>
            <p style={{ color: '#94a3b8', fontSize: '14px', marginBottom: '24px' }}>
                Tải lên tệp ghi lưu lượng mạng để bóc tách luồng (Flows) và phân loại bằng AI thời gian thực (ĐATN).
            </p>

            {/* Khung tải lên tệp */}
            <div style={{
                background: '#0a0f1c',
                border: '2px dashed #334155',
                borderRadius: '12px',
                padding: '40px 20px',
                textAlign: 'center',
                marginBottom: '24px'
            }}>
                <UploadCloud size={48} color="#0ea5e9" style={{ margin: '0 auto 16px auto' }} />
                <h4 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '8px' }}>
                    Chọn hoặc Kéo thả tệp PCAP vào đây
                </h4>
                <p style={{ color: '#64748b', fontSize: '13px', marginBottom: '20px' }}>
                    Hỗ trợ các định dạng: .pcap, .pcapng, .cap (tối đa 100MB)
                </p>

                <input 
                    type="file" 
                    accept=".pcap,.pcapng,.cap" 
                    onChange={handleFileChange}
                    style={{ display: 'none' }}
                    id="pcap-upload-input"
                />
                <label 
                    htmlFor="pcap-upload-input"
                    style={{
                        background: '#1e293b',
                        color: '#f8fafc',
                        border: '1px solid #334155',
                        padding: '10px 20px',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        fontWeight: 'bold',
                        fontSize: '13px',
                        display: 'inline-block',
                        marginRight: '12px'
                    }}
                >
                    {file ? file.name : 'Duyệt tệp tin'}
                </label>

                {file && (
                    <button
                        onClick={handleUpload}
                        disabled={isLoading}
                        style={{
                            background: '#0ea5e9',
                            color: '#fff',
                            border: 'none',
                            padding: '10px 24px',
                            borderRadius: '6px',
                            cursor: isLoading ? 'not-allowed' : 'pointer',
                            fontWeight: 'bold',
                            fontSize: '13px'
                        }}
                    >
                        {isLoading ? `Đang phân tích (${progress}%)` : 'Bắt đầu phân tích'}
                    </button>
                )}

                {isLoading && (
                    <div style={{
                        maxWidth: '560px',
                        margin: '24px auto 0 auto',
                        textAlign: 'left',
                        background: '#0f172a',
                        border: '1px solid #1e293b',
                        borderRadius: '10px',
                        padding: '14px 16px'
                    }}>
                        <div style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            marginBottom: '8px',
                            fontSize: '13px',
                            gap: '12px'
                        }}>
                            <span style={{ color: '#cbd5e1', fontWeight: '500' }}>
                                {stageText || 'Đang phân tích tệp PCAP...'}
                            </span>
                            <span style={{ color: '#38bdf8', fontWeight: 'bold', flexShrink: 0 }}>
                                {progress}%
                            </span>
                        </div>
                        <div style={{
                            width: '100%',
                            height: '10px',
                            background: '#1e293b',
                            borderRadius: '999px',
                            overflow: 'hidden'
                        }}>
                            <div style={{
                                width: `${Math.max(0, Math.min(100, progress))}%`,
                                height: '100%',
                                background: 'linear-gradient(90deg, #0ea5e9 0%, #22c55e 100%)',
                                borderRadius: '999px',
                                transition: 'width 0.3s ease'
                            }} />
                        </div>
                        <div style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            marginTop: '8px',
                            fontSize: '12px',
                            color: '#94a3b8'
                        }}>
                            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '5px' }}>
                                <Clock size={13} color="#38bdf8" />
                                Thời gian còn lại: <strong style={{ color: '#e2e8f0' }}>{etaSeconds != null ? `~${formatDuration(etaSeconds)}` : 'Đang tính...'}</strong>
                            </span>
                            <span>
                                Đã chạy: {formatDuration(elapsedSeconds)}
                            </span>
                        </div>
                    </div>
                )}
            </div>

            {/* Thông báo lỗi */}
            {error && (
                <div style={{
                    background: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid #ef4444',
                    borderRadius: '8px',
                    padding: '16px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    color: '#ef4444',
                    marginBottom: '24px'
                }}>
                    <AlertTriangle size={20} />
                    <span>{error}</span>
                </div>
            )}

            {/* Kết quả phân tích */}
            {result && (
                <div style={{
                    background: '#0a0f1c',
                    border: '1px solid #1e293b',
                    borderRadius: '12px',
                    padding: '24px'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px' }}>
                        <CheckCircle size={22} color="#22c55e" />
                        <h3 style={{ fontSize: '18px', fontWeight: 'bold', margin: 0 }}>
                            Kết Quả Bóc Tách Tệp: {result.filename}
                        </h3>
                    </div>

                    <div style={{
                        display: 'grid',
                        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
                        gap: '16px',
                        marginBottom: '20px'
                    }}>
                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <span style={{ fontSize: '12px', color: '#64748b' }}>Kích thước tệp</span>
                            <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#0ea5e9', marginTop: '4px' }}>
                                {(result.file_size_bytes / 1024).toFixed(1)} KB
                            </div>
                        </div>

                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <span style={{ fontSize: '12px', color: '#64748b' }}>Tổng số Gói tin (Packets)</span>
                            <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#22c55e', marginTop: '4px' }}>
                                {result.total_packets.toLocaleString()}
                            </div>
                        </div>

                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <span style={{ fontSize: '12px', color: '#64748b' }}>Tổng số Luồng (5-Tuple Flows)</span>
                            <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#a855f7', marginTop: '4px' }}>
                                {result.total_flows.toLocaleString()}
                            </div>
                        </div>

                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <span style={{ fontSize: '12px', color: '#64748b' }}>Giao thức chính</span>
                            <div style={{ fontSize: '20px', fontWeight: 'bold', color: '#eab308', marginTop: '4px' }}>
                                {result.protocol}
                            </div>
                        </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px' }}>
                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <h4 style={{ fontSize: '13px', fontWeight: 'bold', marginBottom: '10px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                <Cpu size={15} color="#38bdf8" /> Kết quả phân loại AI-Fusion:
                            </h4>
                            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
                                {(result.predicted_labels && result.predicted_labels.length > 0) ? (
                                    result.predicted_labels.map((lbl, idx) => (
                                        <span key={idx} style={getBadgeStyle(lbl)}>{formatPredictionLabel(lbl)}</span>
                                    ))
                                ) : (
                                    <span style={getBadgeStyle(result.summary_label)}>{formatPredictionLabel(result.summary_label)}</span>
                                )}
                            </div>
                        </div>

                        <div style={{ background: '#0f172a', padding: '16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
                            <h4 style={{ fontSize: '13px', fontWeight: 'bold', marginBottom: '10px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                <Globe size={15} color="#22c55e" /> Tên miền & Thiết bị phát hiện:
                            </h4>
                            <p style={{ margin: '4px 0', fontSize: '13px', color: '#cbd5e1' }}>
                                <strong>Website/SNI:</strong> {(result.websites && result.websites.length > 0) ? result.websites.join(', ') : 'Không phát hiện tên miền'}
                            </p>
                            <p style={{ margin: '4px 0', fontSize: '13px', color: '#cbd5e1' }}>
                                <strong>Luồng tiêu biểu:</strong> {result.src_ip} &rarr; {result.dst_ip}
                            </p>
                            {result.client_ips && result.client_ips.length > 0 && (
                                <p style={{ margin: '4px 0', fontSize: '12px', color: '#38bdf8', fontFamily: 'monospace' }}>
                                    Client IP: {result.client_ips.join(', ')}
                                </p>
                            )}
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

