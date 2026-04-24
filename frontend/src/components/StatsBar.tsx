import React, { memo } from "react";
import { MatchData } from "@/lib/betting";

interface Props {
    matches: MatchData[];
    valueThreshold: number;
}

function StatsBar({ matches, valueThreshold }: Props) {
    const checkValueBet = (prob: number, odd: number) => prob * odd - 1 > valueThreshold;

    const totalValues = matches.reduce((acc, match) => {
        let count = 0;
        const proba = match.proba || match.ai_probabilities;
        if (match.analyzed !== false && proba && match.odds && match.btts !== undefined && match.over25 !== undefined) {
            if (checkValueBet(proba.home_win, match.odds.home_win)) count++;
            if (checkValueBet(proba.draw, match.odds.draw)) count++;
            if (checkValueBet(proba.away_win, match.odds.away_win)) count++;
            if (checkValueBet(match.btts, match.odds.btts_yes)) count++;
            if (checkValueBet(match.over25, match.odds.over25)) count++;
        }
        return acc + count;
    }, 0);

    return (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-gradient-to-br from-indigo-950/80 to-slate-900 border border-indigo-500/20 p-4 rounded-xl shadow-lg relative overflow-hidden group">
                <div className="absolute top-0 right-0 w-16 h-16 bg-indigo-500/10 rounded-full blur-xl -mr-6 -mt-6 group-hover:bg-indigo-500/20 transition-all"></div>
                <p className="text-xs text-indigo-300 font-bold uppercase tracking-wider mb-1">Total Matchs</p>
                <p className="text-2xl font-black text-white">{matches.length}</p>
            </div>
            <div className="bg-gradient-to-br from-cyan-950/80 to-slate-900 border border-cyan-500/20 p-4 rounded-xl shadow-lg relative overflow-hidden group">
                <div className="absolute top-0 right-0 w-16 h-16 bg-cyan-500/10 rounded-full blur-xl -mr-6 -mt-6 group-hover:bg-cyan-500/20 transition-all"></div>
                <p className="text-xs text-cyan-300 font-bold uppercase tracking-wider mb-1">Values Détectées</p>
                <p className="text-2xl font-black text-white">{totalValues}</p>
            </div>
            <div className="bg-gradient-to-br from-amber-950/80 to-slate-900 border border-amber-500/20 p-4 rounded-xl shadow-lg relative overflow-hidden group">
                <div className="absolute top-0 right-0 w-16 h-16 bg-amber-500/10 rounded-full blur-xl -mr-6 -mt-6 group-hover:bg-amber-500/20 transition-all"></div>
                <p className="text-xs text-amber-300 font-bold uppercase tracking-wider mb-1">Seuil Value</p>
                <p className="text-2xl font-black text-white">&gt; {(valueThreshold * 100).toFixed(1)}%</p>
            </div>
            <div className="bg-gradient-to-br from-fuchsia-950/80 to-slate-900 border border-fuchsia-500/20 p-4 rounded-xl shadow-lg relative overflow-hidden group">
                <div className="absolute top-0 right-0 w-16 h-16 bg-fuchsia-500/10 rounded-full blur-xl -mr-6 -mt-6 group-hover:bg-fuchsia-500/20 transition-all"></div>
                <p className="text-xs text-fuchsia-300 font-bold uppercase tracking-wider mb-1">Status Base</p>
                <p className="text-2xl font-black text-white drop-shadow-[0_0_8px_rgba(255,255,255,0.3)]">En direct</p>
            </div>
        </div>
    );
}

export default memo(StatsBar);
