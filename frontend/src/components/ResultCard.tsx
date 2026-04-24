import React from 'react';
import { CheckCircle2, XCircle, Clock } from 'lucide-react';

interface PredictionRecord {
    id: string;
    home_team: string;
    away_team: string;
    league: string;
    date: string;
    status: string;
    final_score: string | null;
    success: boolean | null;
    pick?: string;
    ai_probabilities: {
        home_win: number;
        draw: number;
        away_win: number;
    };
    predicted_score: string | { full_time: string };
    post_mortem?: string;
}

export default function ResultCard({ record }: { record: PredictionRecord }) {
    const isFinished = record.status === "finished";

    const probs = record.ai_probabilities;
    const pickRaw = (record.pick || "").toLowerCase();
    let predictedOutcomeStr = "";
    if (pickRaw.includes("home") || pickRaw === "1") predictedOutcomeStr = record.home_team;
    else if (pickRaw.includes("away") || pickRaw === "2") predictedOutcomeStr = record.away_team;
    else if (pickRaw.includes("draw") || pickRaw === "nul" || pickRaw === "x") predictedOutcomeStr = "Match Nul";
    else {
        if (probs.home_win > probs.away_win && probs.home_win > probs.draw) predictedOutcomeStr = record.home_team;
        else if (probs.away_win > probs.home_win && probs.away_win > probs.draw) predictedOutcomeStr = record.away_team;
        else predictedOutcomeStr = "Match Nul";
    }
    const maxProbSide =
        probs.home_win >= probs.away_win && probs.home_win >= probs.draw
            ? record.home_team
            : probs.away_win >= probs.home_win && probs.away_win >= probs.draw
              ? record.away_team
              : "Match Nul";
    const pickDiffersFromMaxProb = !!record.pick && predictedOutcomeStr !== maxProbSide;

    const dateStr = new Date(record.date).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    return (
        <div className={`p-4 rounded-xl border relative transition-all overflow-hidden bg-slate-900/40 backdrop-blur-sm shadow-sm
      ${isFinished ? (record.success ? 'border-emerald-500/30' : 'border-rose-500/30') : 'border-indigo-500/20'}
    `}>
            {/* Background glow for success/fail */}
            {isFinished && record.success && (
                <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-500/5 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
            )}
            {isFinished && record.success === false && (
                <div className="absolute top-0 right-0 w-32 h-32 bg-rose-500/5 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
            )}

            <div className="flex justify-between items-start mb-3 relative z-10">
                <div>
                    <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                        {record.league}
                    </span>
                    <span className="text-xs text-slate-500 ml-2">{dateStr}</span>
                </div>

                {isFinished ? (
                    record.success ? (
                        <div className="flex items-center gap-1.5 text-emerald-400 bg-emerald-400/10 px-2 py-1 rounded-md border border-emerald-400/20">
                            <CheckCircle2 className="w-4 h-4" />
                            <span className="text-xs font-bold tracking-wide">SUCCÈS</span>
                        </div>
                    ) : (
                        <div className="flex items-center gap-1.5 text-rose-400 bg-rose-400/10 px-2 py-1 rounded-md border border-rose-400/20">
                            <XCircle className="w-4 h-4" />
                            <span className="text-xs font-bold tracking-wide">ÉCHEC</span>
                        </div>
                    )
                ) : (
                    <div className="flex items-center gap-1.5 text-amber-400 bg-amber-400/10 px-2 py-1 rounded-md border border-amber-400/20">
                        <Clock className="w-4 h-4" />
                        <span className="text-xs font-bold tracking-wide">EN ATTENTE</span>
                    </div>
                )}
            </div>

            <div className="flex justify-between items-center relative z-10">
                <div className="flex-1 text-right font-medium text-slate-200">
                    {record.home_team}
                </div>

                <div className="mx-6 text-center shrink-0">
                    {isFinished ? (
                        <div className="text-2xl font-black tracking-widest text-white px-4 py-1.5 bg-slate-950 rounded-lg border border-slate-800 shadow-inner">
                            {record.final_score}
                        </div>
                    ) : (
                        <div className="text-sm font-bold tracking-widest text-slate-500 px-3 py-1 bg-slate-800/50 rounded-lg">
                            VS
                        </div>
                    )}
                </div>

                <div className="flex-1 text-left font-medium text-slate-200">
                    {record.away_team}
                </div>
            </div>

            <div className="mt-4 pt-4 border-t border-slate-800/50 flex justify-between items-center relative z-10">
                <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold mb-1">Pari 1X2 (fiche)</p>
                    <p className="text-sm text-cyan-400 font-bold">{predictedOutcomeStr}</p>
                    {pickDiffersFromMaxProb && (
                        <p className="text-[10px] text-amber-400/90 mt-1">
                            (max proba modèle : {maxProbSide})
                        </p>
                    )}
                </div>
                <div className="text-right">
                    <p className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold mb-1">Score Prédit</p>
                    <p className="text-sm text-slate-300 font-mono font-bold bg-slate-800 px-2 py-0.5 rounded border border-slate-700">
                        {typeof record.predicted_score === "string"
                            ? record.predicted_score
                            : record.predicted_score?.full_time}
                    </p>
                </div>
            </div>

            {record.post_mortem && (
                <div className="mt-3 pt-3 border-t border-rose-500/30 bg-rose-500/5 -mx-4 -mb-4 px-4 pb-4">
                    <p className="text-[10px] uppercase tracking-wider text-rose-400 font-bold mb-1.5 flex items-center gap-1.5">
                        <XCircle className="w-3.5 h-3.5" />
                        Autopsie de l&apos;échec (IA)
                    </p>
                    <p className="text-xs text-rose-200/90 leading-relaxed font-medium">
                        {record.post_mortem}
                    </p>
                </div>
            )}
        </div>
    );
}
