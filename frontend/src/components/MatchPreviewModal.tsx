import React, { useEffect, useState } from "react";
import { X, ShieldAlert, Zap, TrendingUp, Info } from "lucide-react";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip as RechartsTooltip } from "recharts";
import { readJsonSafe } from "@/lib/http";

interface PreviewData {
    title: string;
    meta: {
        league: string;
        date: string;
        venue: string;
    };
    executive_summary: string;
    betting_odds: Record<string, number>;
    key_factors: string[];
    tactical_outlook: Record<string, string>;
    predicted_tactics?: {
        home_tactics: {
            formation: string;
            playstyle: string;
            key_player_role: string;
        };
        away_tactics: {
            formation: string;
            playstyle: string;
            key_player_role: string;
        };
        matchup_narrative: string;
        expected_game_flow: string;
    };
    tactical_dimensions?: {
        subject: string;
        home: number;
        away: number;
        fullMark: number;
    }[];
    prediction_edge: {
        ai_direction: string;
        edge_commentary: string;
        risk_factor: string;
    };
    risk_management?: {
        stake_percent: number;
        stake_amount: number;
        edge: number;
        recommendation: string;
    };
}

interface Props {
    matchId: string;
    onClose: () => void;
}

import { API_URL } from "@/lib/api";

export default function MatchPreviewModal({ matchId, onClose }: Props) {
    const [data, setData] = useState<PreviewData | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchPreview = async () => {
            try {
                const res = await fetch(`${API_URL}/match-preview/${matchId}`);
                const { json, rawText, status } = await readJsonSafe<PreviewData & { error?: string }>(res);
                if (json === null) {
                    throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
                }
                if (json.error) throw new Error(json.error);
                setData(json);
            } catch (err) {
                console.error("Failed to fetch preview:", err);
            } finally {
                setLoading(false);
            }
        };
        fetchPreview();
    }, [matchId]);

    if (loading) {
        return (
            <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-[100] flex items-center justify-center p-4">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-cyan-500"></div>
            </div>
        );
    }

    if (!data) return null;

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-[100] flex items-center justify-center p-4 overflow-y-auto">
            <div className="bg-slate-900 border border-slate-700 w-full max-w-2xl rounded-xl shadow-2xl relative animate-in fade-in zoom-in duration-200">
                <button 
                    onClick={onClose}
                    className="absolute top-4 right-4 text-slate-400 hover:text-white transition-colors"
                >
                    <X size={20} />
                </button>

                <div className="p-8">
                    {/* Header */}
                    <div className="border-b border-slate-800 pb-6 mb-6">
                        <h2 className="text-2xl font-black text-white mb-2">{data.title}</h2>
                        <div className="flex flex-wrap gap-4 text-xs text-slate-400 font-medium">
                            <span className="bg-slate-800 px-2 py-1 rounded text-slate-300 border border-slate-700">{data.meta.league}</span>
                            <span className="flex items-center gap-1"><Info size={14}/> {data.meta.date}</span>
                            <span className="flex items-center gap-1"><Zap size={14} className="text-cyan-400"/> {data.meta.venue}</span>
                        </div>
                    </div>

                    {/* Executive Summary */}
                    <section className="mb-8">
                        <h3 className="text-sm font-bold text-cyan-400 uppercase tracking-widest mb-3 flex items-center gap-2">
                            <Zap size={16} /> Résumé Exécutif
                        </h3>
                        <p className="text-slate-300 leading-relaxed text-sm bg-slate-800/30 p-4 rounded-lg border border-slate-800">
                            {data.executive_summary}
                        </p>
                    </section>

                    {/* Key factors */}
                    <section className="mb-8">
                        <h3 className="text-sm font-bold text-amber-400 uppercase tracking-widest mb-4 flex items-center gap-2">
                            <TrendingUp size={16} /> Facteurs Clés du Match
                        </h3>
                        <div className="grid grid-cols-1 gap-3">
                            {data.key_factors.map((factor, i) => (
                                <div key={i} className="flex gap-3 text-sm text-slate-300">
                                    <span className="text-amber-500 font-bold">{i+1}.</span>
                                    <span>{factor}</span>
                                </div>
                            ))}
                        </div>
                    </section>

                    {/* Tactical outlook */}
                    <section className="mb-8">
                        <h3 className="text-sm font-bold text-indigo-400 uppercase tracking-widest mb-4">Perspective Tactique</h3>
                        
                        {/* New Tactical Predictions UI */}
                        {data.predicted_tactics && (
                            <div className="bg-slate-800/80 border border-indigo-500/30 rounded-xl p-5 mb-6">
                                <h4 className="text-center font-black text-indigo-300 mb-4 text-sm">{data.predicted_tactics.matchup_narrative}</h4>
                                <div className="grid grid-cols-2 gap-4 text-center">
                                    <div className="flex flex-col items-center p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                                        <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider mb-1">Système Attendu ({data.title.split('vs')[0].trim()})</span>
                                        <span className="text-xl font-black text-white bg-slate-800 px-3 py-1 rounded shadow-inner">{data.predicted_tactics.home_tactics.formation}</span>
                                        <span className="text-xs text-indigo-400 font-medium mt-2">{data.predicted_tactics.home_tactics.playstyle}</span>
                                        <span className="text-[10px] text-slate-500 mt-1 italic">Clé: {data.predicted_tactics.home_tactics.key_player_role}</span>
                                    </div>
                                    <div className="flex flex-col items-center p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                                        <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider mb-1">Système Attendu ({data.title.split('vs')[1].trim()})</span>
                                        <span className="text-xl font-black text-white bg-slate-800 px-3 py-1 rounded shadow-inner">{data.predicted_tactics.away_tactics.formation}</span>
                                        <span className="text-xs text-indigo-400 font-medium mt-2">{data.predicted_tactics.away_tactics.playstyle}</span>
                                        <span className="text-[10px] text-slate-500 mt-1 italic">Clé: {data.predicted_tactics.away_tactics.key_player_role}</span>
                                    </div>
                                </div>
                                <div className="mt-4 pt-3 border-t border-slate-700/50 text-center text-xs text-slate-300">
                                    <span className="font-bold text-slate-400 mr-2">Physionomie prévue:</span>
                                    {data.predicted_tactics.expected_game_flow}
                                </div>
                            </div>
                        )}

                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-stretch">
                            {/* Textual descriptions */}
                            <div className="flex flex-col gap-4">
                                {Object.entries(data.tactical_outlook).map(([team, desc]) => (
                                    <div key={team} className="bg-slate-800/50 p-4 rounded-lg border border-slate-700/50 flex-1">
                                        <h4 className="font-bold text-white text-xs mb-2 uppercase flex items-center gap-2">
                                           <div className={`w-3 h-3 rounded-full ${team === data.title.split('vs')[0].trim() ? 'bg-indigo-500' : 'bg-rose-500'}`}></div>
                                           {team}
                                        </h4>
                                        <p className="text-slate-400 text-xs leading-relaxed">{desc}</p>
                                    </div>
                                ))}
                            </div>

                            {/* Radar Chart */}
                            {data.tactical_dimensions && data.tactical_dimensions.length > 0 && (
                                <div className="bg-slate-800/50 rounded-lg border border-slate-700/50 p-4 flex flex-col items-center justify-center min-h-[250px] relative">
                                    <h4 className="font-bold text-slate-400 text-xs mb-2 uppercase text-center w-full">Empreinte Tactique Comparée</h4>
                                    <div className="w-full h-[220px]">
                                        <ResponsiveContainer width="100%" height="100%">
                                            <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data.tactical_dimensions}>
                                                <PolarGrid stroke="#334155" />
                                                <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 10, fontWeight: 'bold' }} />
                                                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
                                                <RechartsTooltip 
                                                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', fontSize: '12px' }}
                                                    itemStyle={{ fontWeight: 'bold' }}
                                                />
                                                <Radar name={data.title.split('vs')[0].trim()} dataKey="home" stroke="#6366f1" fill="#6366f1" fillOpacity={0.4} />
                                                <Radar name={data.title.split('vs')[1].trim()} dataKey="away" stroke="#f43f5e" fill="#f43f5e" fillOpacity={0.4} />
                                            </RadarChart>
                                        </ResponsiveContainer>
                                    </div>
                                </div>
                            )}
                        </div>
                    </section>

                    {/* Prediction Edge & Kelly Recommendation */}
                    <section>
                        <h3 className="text-sm font-bold text-emerald-400 uppercase tracking-widest mb-4">Signal de Pari & Gestion du Risque</h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div className="bg-slate-800/50 p-5 rounded-xl border border-emerald-500/20">
                                <div className="flex items-center gap-3 mb-3">
                                    <div className="p-2 bg-emerald-500/10 rounded-lg">
                                        <TrendingUp className="w-5 h-5 text-emerald-500" />
                                    </div>
                                    <h4 className="font-bold text-white text-sm">Avantage Détecté</h4>
                                </div>
                                <p className="text-emerald-400 font-bold text-lg mb-1">{data.prediction_edge.ai_direction}</p>
                                <p className="text-slate-400 text-xs leading-relaxed">{data.prediction_edge.edge_commentary}</p>
                            </div>

                            {data.risk_management && data.risk_management.stake_percent > 0 ? (
                                <div className="bg-indigo-900/40 p-5 rounded-xl border border-indigo-500/30 relative overflow-hidden">
                                    <div className="absolute top-0 right-0 p-2 opacity-10">
                                        <Zap className="w-12 h-12 text-indigo-400" />
                                    </div>
                                    <div className="flex items-center gap-3 mb-3">
                                        <div className="p-2 bg-indigo-500/20 rounded-lg">
                                            <ShieldAlert className="w-5 h-5 text-indigo-400" />
                                        </div>
                                        <h4 className="font-bold text-white text-sm uppercase italic">Recommandation Syndicate</h4>
                                    </div>
                                    <div className="flex items-end gap-2 mb-2">
                                        <span className="text-3xl font-black text-white">{data.risk_management.stake_percent}%</span>
                                        <span className="text-indigo-300 text-xs font-bold mb-1">du capital</span>
                                    </div>
                                    <div className="px-3 py-1 bg-indigo-500/30 rounded-full text-[10px] font-black text-indigo-200 inline-block uppercase tracking-tighter">
                                        {data.risk_management.recommendation}
                                    </div>
                                    <p className="text-slate-500 text-[10px] mt-3 italic border-t border-indigo-500/10 pt-2">
                                        Calculé via Fractional Kelly (0.25x) - Edge: {data.risk_management.edge}%
                                    </p>
                                </div>
                            ) : (
                                <div className="bg-slate-800/30 p-5 rounded-xl border border-slate-700 flex flex-col items-center justify-center text-center">
                                    <Info className="w-6 h-6 text-slate-500 mb-2" />
                                    <p className="text-slate-400 text-xs font-medium">Banc de touche: L'IA ne recommande aucune mise sur ce match (Valeur insuffisante).</p>
                                </div>
                            )}
                        </div>
                    </section>
                </div>
            </div>
        </div>
    );
}
