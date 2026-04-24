import React, { useState, useEffect } from 'react';
import { RefreshCw, History, Trophy, Zap } from 'lucide-react';
import ResultCard from './ResultCard';
import { API_URL } from '@/lib/api';
import { readJsonSafe } from '@/lib/http';

export default function ResultsDashboard() {
    const [history, setHistory] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);

    const fetchResults = async () => {
        setLoading(true);
        try {
            const url = API_URL + (process.env.NODE_ENV === 'production' ? "/results" : "/history");

            const res = await fetch(url);
            const { json: data, rawText, status } = await readJsonSafe<any>(res);
            if (data === null) {
                throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
            }
            
            // Handle both formats (array or object with .results)
            if (Array.isArray(data)) {
                setHistory(data);
            } else {
                setHistory(data.results || []);
            }
        } catch (err) {
            console.error("Failed to fetch results", err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchResults();
        // Auto refresh every minute just in case
        const interval = setInterval(fetchResults, 60000);
        return () => clearInterval(interval);
    }, []);

    const finishedMatches = history.filter(h => h.status === "finished");
    const pendingMatches = history.filter(h => h.status === "pending");

    const successCount = finishedMatches.filter(h => h.success).length;
    const successRate = finishedMatches.length > 0
        ? Math.round((successCount / finishedMatches.length) * 100)
        : 0;

    return (
        <div className="space-y-6">
            <div className="bg-slate-900/60 backdrop-blur-sm rounded-2xl border border-indigo-500/20 p-6 shadow-[0_0_30px_rgba(99,102,241,0.05)] flex flex-col md:flex-row items-center justify-between gap-6">
                <div className="flex items-center gap-4">
                    <div className="h-12 w-12 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center">
                        <Trophy className="h-6 w-6 text-emerald-400" />
                    </div>
                    <div>
                        <h2 className="text-xl font-bold tracking-tight text-white">Validation IA</h2>
                        <p className="text-sm text-slate-400 font-medium tracking-wide">
                            Historique des prédictions (24 dernières heures)
                        </p>
                    </div>
                </div>

                <div className="flex gap-6">
                    <div className="text-center px-6 py-2 bg-slate-800/50 rounded-lg border border-slate-700">
                        <p className="text-xs uppercase tracking-wider text-slate-400 font-bold mb-1">Taux de Réussite</p>
                        <p className={`text-2xl font-black ${successRate >= 60 ? 'text-emerald-400' : 'text-amber-400'}`}>
                            {successRate}%
                        </p>
                    </div>
                    <div className="text-center px-4 py-2">
                        <p className="text-xs uppercase tracking-wider text-slate-400 font-bold mb-1">En Cours</p>
                        <p className="text-2xl font-black text-slate-300">{pendingMatches.length}</p>
                    </div>
                </div>
            </div>

            <div className="flex items-center justify-between mb-2">
                <h3 className="text-sm font-bold tracking-widest uppercase text-slate-400 flex items-center gap-2">
                    <History className="h-4 w-4" />
                    Derniers Matchs
                </h3>
                <div className="flex gap-2">
                    <button
                        onClick={async () => {
                            if (!window.confirm("Voulez-vous recalibrer la stratégie Syndicate à partir du dernier rapport de backtest ?")) return;
                            try {
                                const res = await fetch(`${API_URL}/admin/recalibrate`, { method: 'POST' });
                                const { json: data, rawText, status } = await readJsonSafe<{ message?: string; error?: string }>(res);
                                if (data === null) {
                                    throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
                                }
                                alert(data.message || "Calibration terminée !");
                            } catch (_e) {
                                alert("Erreur lors de la calibration.");
                            }
                        }}
                        className="p-2 rounded-lg border bg-slate-800 border-indigo-500/30 text-indigo-400 hover:bg-slate-700 hover:text-white text-xs font-semibold transition-all flex items-center gap-2"
                    >
                        <Zap className="h-3 w-3" />
                        Recalibrer Stratégie
                    </button>
                    <button
                        onClick={fetchResults}
                        disabled={loading}
                        className={`p-2 rounded-lg border flex items-center gap-2 text-xs font-semibold transition-all ${loading ? 'bg-slate-800 border-slate-700 text-slate-500' : 'bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700 hover:text-white'}`}
                    >
                        <RefreshCw className={`h-3 w-3 ${loading ? 'animate-spin' : ''}`} />
                        Rafraîchir
                    </button>
                </div>
            </div>

            {loading && history.length === 0 ? (
                <div className="flex items-center justify-center p-12">
                    <RefreshCw className="h-8 w-8 text-indigo-500 animate-spin" />
                </div>
            ) : history.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-gray-800 bg-gray-900/50 p-12 text-center text-gray-500">
                    <p className="font-medium text-lg text-slate-400 mb-2">Aucune prédiction enregistrée</p>
                    <p className="text-sm">L&apos;IA enregistrera les matchs dès qu&apos;ils seront analysés puis les validera ici après la fin du temps réglementaire.</p>
                </div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                    {history.map((record, idx) => (
                        <ResultCard key={`${record.id}-${idx}`} record={record} />
                    ))}
                </div>
            )}
        </div>
    );
}
