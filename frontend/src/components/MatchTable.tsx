import React, { memo, useState } from "react";
import { MatchData, getBestPick, LIVE_PLAYING_STATUSES } from "@/lib/betting";
import MatchPreviewModal from "./MatchPreviewModal";
import { Zap, Briefcase } from "lucide-react";

interface Props {
    matches: MatchData[];
    onSelect: (id: string) => void;
    selectedId: string | null;
    valueThreshold: number;
}



function MatchTable({ matches, onSelect, selectedId, valueThreshold }: Props) {
    const [previewId, setPreviewId] = useState<string | null>(null);

    return (
        <div className="overflow-x-auto h-full">
            {previewId && (
                <MatchPreviewModal 
                    matchId={previewId} 
                    onClose={() => setPreviewId(null)} 
                />
            )}
            <table className="w-full text-left text-sm whitespace-nowrap">
                <thead className="bg-gray-800/80 text-gray-400 text-[10px] uppercase tracking-wider font-semibold border-b border-gray-700/50 sticky top-0 z-10 backdrop-blur-md">
                    <tr>
                        <th className="px-5 py-3">Match & Ligue</th>
                        <th className="px-3 py-3 text-center">Home (1)</th>
                        <th className="px-3 py-3 text-center">Draw (X)</th>
                        <th className="px-3 py-3 text-center">Away (2)</th>
                    </tr>
                </thead>
                <tbody className="divide-y divide-gray-800/50">
                    {matches.map((match) => {
                        const isSelected = match.id === selectedId;
                        const matchDate = new Date(match.date).toLocaleDateString('fr-FR', { weekday: 'short', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });

                        const proba = match.proba || match.ai_probabilities;
                        if (match.analyzed === false || !proba || !match.odds) {
                            return (
                                <tr
                                    key={match.id}
                                    onClick={() => onSelect(match.id)}
                                    className={`cursor-pointer transition-colors duration-200 group ${isSelected ? "bg-indigo-900/30 border-l-[3px] border-l-indigo-500" : "hover:bg-gray-800/40 border-l-[3px] border-l-transparent"
                                        }`}
                                >
                                    <td className="px-5 py-3.5">
                                        <div className="flex flex-col gap-0.5">
                                            <div className="font-bold text-gray-200 text-sm flex items-center gap-2">
                                                {match.home_team} <span className="text-gray-500 font-normal text-xs">vs</span> {match.away_team}
                                            </div>
                                            <div className="flex items-center gap-2 mt-1 flex-wrap">
                                                <span className="text-[10px] bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded border border-slate-700">{match.league}</span>
                                                <span className="text-[10px] text-gray-500">{matchDate}</span>
                                            </div>
                                        </div>
                                    </td>
                                    <td colSpan={3} className="px-3 py-3 text-center text-xs text-gray-500 italic">
                                        Cliquer pour scanner ce match
                                    </td>
                                </tr>
                            );
                        }

                        const hEdge = proba.home_win * match.odds.home_win - 1;
                        const dEdge = proba.draw * match.odds.draw - 1;
                        const aEdge = proba.away_win * match.odds.away_win - 1;

                        const hVal = hEdge > valueThreshold;
                        const dVal = dEdge > valueThreshold;
                        const aVal = aEdge > valueThreshold;

                        const bestPick = getBestPick(match, valueThreshold);

                        return (
                            <tr
                                key={match.id}
                                onClick={() => onSelect(match.id)}
                                className={`cursor-pointer transition-all duration-300 group ${isSelected ? "bg-gradient-to-r from-indigo-900/60 to-slate-900/40 border-l-[4px] border-l-indigo-500 shadow-[inset_4px_0_15px_rgba(99,102,241,0.2)]" : "hover:bg-gray-800/40 border-l-[4px] border-l-transparent"
                                    }`}
                            >
                                <td className="px-5 py-3.5">
                                    <div className="flex flex-col gap-0.5">
                                        <div className="font-bold text-gray-200 text-sm flex items-center gap-2">
                                            {match.home_team} <span className="text-gray-500 font-normal text-xs">vs</span> {match.away_team}
                                        </div>
                                        <div className="flex items-center gap-2 mt-1 flex-wrap">
                                            <span className="text-[10px] bg-slate-800 text-slate-300 px-1.5 py-0.5 rounded border border-slate-700">{match.league}</span>
                                            <span className="text-[10px] text-gray-500">{matchDate}</span>
                                            {match.liveStatus && LIVE_PLAYING_STATUSES.has(match.liveStatus.status) && (
                                                <div className="flex items-center gap-2 ml-2 bg-red-900/40 border border-red-500/50 px-2 py-0.5 rounded">
                                                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse"></span>
                                                    <span className="text-sm font-bold text-red-100">{match.liveStatus.elapsed}&apos;</span>
                                                    <span className="text-[11px] font-black text-white ml-1">
                                                        {match.liveStatus.home_score} - {match.liveStatus.away_score}
                                                    </span>
                                                </div>
                                            )}
                                            {match.liveStatus && match.liveStatus.status === "FT" && (
                                                <span className="text-[10px] bg-gray-700 text-gray-200 px-1.5 py-0.5 rounded border border-gray-600 font-bold ml-2">
                                                    FT {match.liveStatus.home_score} - {match.liveStatus.away_score}
                                                </span>
                                            )}
                                        </div>
                                        {bestPick && (
                                            <div className="mt-1.5 flex items-center gap-1.5 flex-wrap">
                                                <span className="text-[10px] font-bold text-cyan-400 bg-cyan-900/30 border border-cyan-500/50 px-1.5 py-0.5 rounded flex gap-1 items-center">
                                                    🔥 Best Pick: {bestPick.label} @{bestPick.odd.toFixed(2)}
                                                </span>
                                                <button
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        setPreviewId(match.id);
                                                    }}
                                                    className="text-[10px] font-black text-white bg-indigo-600 hover:bg-indigo-500 px-2 py-0.5 rounded transition-colors uppercase tracking-tight"
                                                >
                                                    Analyse IA
                                                </button>
                                                {match.steamer_data?.sharp_action && (
                                                    <span className="text-[10px] font-bold text-amber-400 bg-amber-900/30 border border-amber-500/50 px-1.5 py-0.5 rounded flex gap-1 items-center animate-pulse">
                                                        💼 Action Sharp Detectée
                                                    </span>
                                                )}
                                                {match.steamer_data?.public_trap && (
                                                    <span className="text-[10px] font-bold text-red-400 bg-red-900/30 border border-red-500/50 px-1.5 py-0.5 rounded flex gap-1 items-center">
                                                        🪤 Piège Public
                                                    </span>
                                                )}
                                                {(match.steamer_data?.do_not_chase?.home ||
                                                    match.steamer_data?.do_not_chase?.draw ||
                                                    match.steamer_data?.do_not_chase?.away) && (
                                                    <span
                                                        title="Cote effondrée vs ouverture : la value a probablement été prise"
                                                        className="text-[10px] font-bold text-rose-300 bg-rose-950/50 border border-rose-500/40 px-1.5 py-0.5 rounded"
                                                    >
                                                        Ne pas chasser
                                                    </span>
                                                )}
                                                {match.sharp_money && (
                                                    <span className={`text-[10px] font-bold border px-1.5 py-0.5 rounded flex gap-1 items-center animate-pulse shadow-sm ${
                                                        match.sharp_money.type === 'RLM' 
                                                        ? 'text-fuchsia-400 bg-fuchsia-900/40 border-fuchsia-500/50 shadow-fuchsia-500/20' 
                                                        : 'text-amber-400 bg-amber-900/40 border-amber-500/50 shadow-amber-500/20'
                                                    }`}>
                                                        {match.sharp_money.type === 'RLM' ? '🚨 RLM DETECTÉ' : '💼 SHARP MONEY'}
                                                    </span>
                                                )}
                                                {match.strategy_score && (
                                                    <span className={`text-[10px] font-bold border px-1.5 py-0.5 rounded flex gap-1 items-center shadow-[0_0_10px_rgba(236,72,153,0.2)] ${
                                                        match.strategy_score.confidence > 70 
                                                        ? 'text-pink-400 bg-pink-900/40 border-pink-500/50' 
                                                        : 'text-slate-400 bg-slate-800 border-slate-700'
                                                    }`}>
                                                        <Zap className="w-3 h-3" /> Alpha: {match.strategy_score.confidence}%
                                                    </span>
                                                )}
                                                {match.syndicate_report?.decision === 'BET' && (
                                                    <span className="text-[10px] font-black text-white bg-emerald-600 border border-emerald-400/50 px-1.5 py-0.5 rounded flex gap-1 items-center shadow-[0_0_10px_rgba(16,185,129,0.3)] animate-pulse">
                                                        <Briefcase className="w-3 h-3" /> ELITE BET
                                                    </span>
                                                )}
                                            </div>
                                        )}
                                        {match.predicted_score && (
                                            <div className="mt-1.5 flex items-center gap-1.5">
                                                <span className="text-[10px] font-medium text-slate-300 bg-slate-800 border border-slate-700 px-1.5 py-0.5 rounded flex gap-1 items-center">
                                                    🎯 Pred: {match.predicted_score.full_time} (MT: {match.predicted_score.half_time})
                                                </span>
                                            </div>
                                        )}
                                    </div>
                                </td>
                                <td className="px-3 py-3 text-center">
                                    <OddDisplay 
                                        odd={match.odds.home_win} 
                                        isValue={hVal} 
                                        edge={hEdge} 
                                        drop={match.steamer_data?.drop_home}
                                    />
                                </td>
                                <td className="px-3 py-3 text-center">
                                    <OddDisplay odd={match.odds.draw} isValue={dVal} edge={dEdge} />
                                </td>
                                <td className="px-3 py-3 text-center">
                                    <OddDisplay 
                                        odd={match.odds.away_win} 
                                        isValue={aVal} 
                                        edge={aEdge} 
                                        drop={match.steamer_data?.drop_away}
                                    />
                                </td>
                            </tr>
                        );
                    })}
                </tbody>
            </table>
        </div>
    );
}

const OddDisplay = memo(({ odd, isValue, edge, drop }: { odd: number; isValue: boolean; edge: number; drop?: number }) => (
    <div className="flex flex-col items-center justify-center">
        <div className="relative">
            <span className={`px-2.5 py-1 rounded text-xs font-mono font-black transition-all shadow-sm flex items-center gap-1 ${isValue ? "bg-cyan-500 text-slate-900 shadow-[0_0_12px_rgba(6,182,212,0.6)]" : "text-gray-400 bg-slate-800/50 border border-slate-700/50"
                }`}>
                {odd.toFixed(2)}
                {drop !== undefined && Math.abs(drop) > 0.02 && (
                    <span className={`text-[9px] ${drop > 0 ? "text-red-500" : "text-green-500"}`}>
                        {drop > 0 ? "▼" : "▲"}
                    </span>
                )}
            </span>
        </div>
        {isValue && (
            <span className="text-[9px] text-cyan-300 mt-1 font-bold bg-cyan-900/40 px-1 rounded">
                +{(edge * 100).toFixed(1)}%
            </span>
        )}
    </div>
));
OddDisplay.displayName = "OddDisplay";

export default memo(MatchTable);
