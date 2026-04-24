import React, { memo } from "react";
import { MatchData, getBestPick, LIVE_PLAYING_STATUSES } from "@/lib/betting";
import { Calendar, Trophy, Brain, Gauge, Briefcase, Info } from "lucide-react";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip as RechartsTooltip, Legend } from 'recharts';
import { TrendingDown, TrendingUp, AlertTriangle, ShieldAlert, Target, Zap, CheckCircle2, Activity } from "lucide-react";
import { API_URL } from "@/lib/api";
import { readJsonSafe } from "@/lib/http";

interface Props {
    match: MatchData;
    valueThreshold: number;
}

const checkValueBet = (prob: number, odd: number, threshold: number) => prob * odd - 1 > threshold;

type ProbKey = "home_win" | "draw" | "away_win";
const PROB_KEYS: { key: ProbKey; label: string }[] = [
    { key: "home_win", label: "Local (1)" },
    { key: "draw", label: "Nul (X)" },
    { key: "away_win", label: "Visiteur (2)" },
];

function MatchDetail({ match, valueThreshold }: Props) {
    const matchDate = new Date(match.date).toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });

    const bestPick = getBestPick(match, valueThreshold);

    return (
        <div className="flex flex-col gap-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="border-b border-gray-800 pb-5">
                <h2 className="text-2xl font-black tracking-tight text-white mb-3">
                    {match.home_team} <span className="text-gray-500 text-base font-medium mx-2">VS</span> {match.away_team}
                </h2>

                <div className="flex flex-col gap-2">
                    <div className="flex items-center gap-2 text-sm text-slate-400">
                        <Trophy className="h-4 w-4 text-slate-500" />
                        <span className="font-semibold">{match.league}</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm text-slate-400">
                        <Calendar className="h-4 w-4 text-slate-500" />
                        <span>{matchDate}</span>
                    </div>
                    {match.liveStatus && LIVE_PLAYING_STATUSES.has(match.liveStatus.status) && (
                        <div className="flex items-center gap-3 mt-2 bg-red-900/20 border border-red-500/30 p-3 rounded-lg w-fit">
                            <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse"></span>
                            <span className="text-sm font-bold text-red-400">{match.liveStatus.elapsed}&apos;</span>
                            <span className="text-2xl font-black text-white px-3">
                                {match.liveStatus.home_score} - {match.liveStatus.away_score}
                            </span>
                        </div>
                    )}
                    {match.liveStatus && match.liveStatus.status === "FT" && (
                        <div className="flex items-center gap-3 mt-2 bg-slate-800 border border-slate-700 p-3 rounded-lg w-fit">
                            <span className="text-sm font-bold text-slate-400">Terminé</span>
                            <span className="text-2xl font-black text-white px-3">
                                {match.liveStatus.home_score} - {match.liveStatus.away_score}
                            </span>
                        </div>
                    )}
                </div>

                <div className="flex flex-col gap-2 mt-4">
                    {match.is_demo && (
                        <div className="rounded-lg border border-amber-500/50 bg-amber-950/40 px-3 py-2 text-xs text-amber-100 leading-relaxed">
                            <strong>Démonstration :</strong> fixture d&apos;exemple (API sans matchs). Tout est illustratif.
                        </div>
                    )}
                    {(match.critical_fallback || match.data_status === "CRITICAL") && (
                        <div className="rounded-lg border border-red-500/40 bg-red-950/30 px-3 py-2 text-xs text-red-100 leading-relaxed">
                            <strong>Données critiques limitées :</strong> stats équipe très pauvres. Probas et edges à interpréter avec prudence.
                        </div>
                    )}
                    {match.data_status === "PARTIAL" && !match.critical_fallback && (
                        <div className="rounded-lg border border-amber-500/40 bg-amber-950/25 px-3 py-2 text-xs text-amber-100 leading-relaxed">
                            <strong>Données partielles :</strong> une partie des indicateurs repose sur des valeurs par défaut ou un historique réduit.
                        </div>
                    )}
                    {match.event_layer?.data_source === "synthetic" && (
                        <div className="rounded-lg border border-violet-500/40 bg-violet-950/30 px-3 py-2 text-xs text-violet-100 leading-relaxed">
                            <strong>Couche événements :</strong> flux synthétique (pas d&apos;événements réels match par match). Activez <code className="text-violet-200">SYNDICATE_SYNTHETIC_EVENTS=1</code> si vous acceptez ce mode.
                        </div>
                    )}
                    {match.ai_consensus?.is_uncertain && (
                        <div className="rounded-lg border border-sky-500/40 bg-sky-950/30 px-3 py-2 text-xs text-sky-100 leading-relaxed">
                            <strong>1N2 serré :</strong> le score le plus probable peut être orienté &quot;parité&quot; par règle interne — ce n&apos;est pas une certitude de match nul.
                        </div>
                    )}
                </div>

                <div className="flex flex-wrap gap-2 mt-4">
                    {match.is_quantum_elite && (
                        <div className="bg-gradient-to-r from-cyan-600/30 to-purple-600/30 border border-cyan-400/50 px-3 py-1.5 rounded-lg flex items-center gap-2 shadow-[0_0_15px_rgba(34,211,238,0.2)]">
                            <Zap className="h-4 w-4 text-cyan-400 fill-cyan-400" />
                            <span className="text-xs font-black text-cyan-500 uppercase tracking-wider">💎 QUANTUM ELITE (82% WIN)</span>
                        </div>
                    )}
                    {match.is_vulnerable_giant && (
                        <div className="bg-rose-500/10 border border-rose-500/50 px-3 py-1.5 rounded-lg flex items-center gap-2 animate-pulse">
                            <ShieldAlert className="h-4 w-4 text-rose-500" />
                            <span className="text-xs font-black text-rose-500 uppercase tracking-wider">GÉANT VULNÉRABLE</span>
                        </div>
                    )}
                    {match.steamer_data?.sharp_action && !match.sharp_money && (
                        <div className={`px-3 py-1.5 rounded-lg flex items-center gap-2 border ${
                            match.syndicate_report?.market_signal?.includes("Elite") 
                            ? "bg-amber-500/10 border-amber-500/50 text-amber-500 shadow-[0_0_10px_rgba(245,158,11,0.2)]" 
                            : "bg-cyan-500/10 border-cyan-500/50 text-cyan-500"
                        }`}>
                            {match.syndicate_report?.market_signal?.includes("Elite") ? <Zap className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
                            <span className="text-xs font-black uppercase tracking-wider">
                                {match.syndicate_report?.market_signal?.includes("Elite") ? "ELITE SNIPER DETECTÉ" : "MOUVEMENT SYNDICAT"}
                            </span>
                        </div>
                    )}
                    {match.sharp_money && (
                        <div className={`border px-3 py-1.5 rounded-lg flex items-center gap-2 animate-pulse ${
                            match.sharp_money.type === 'RLM' 
                            ? 'bg-fuchsia-900/40 border-fuchsia-500/50 text-fuchsia-400 shadow-[0_0_15px_rgba(232,121,249,0.3)]' 
                            : 'bg-amber-900/40 border-amber-500/50 text-amber-400 shadow-[0_0_15px_rgba(251,191,36,0.3)]'
                        }`}>
                            <AlertTriangle className="h-4 w-4" />
                            <span className="text-xs font-black uppercase tracking-wider">
                                {match.sharp_money.type === 'RLM' ? '🚨 RLM DETECTÉ' : '💼 SHARP MONEY : ' + match.sharp_money.target}
                            </span>
                        </div>
                    )}
                </div>

                {bestPick && (
                    <div className="mt-6 bg-slate-800 border-2 border-emerald-500/80 p-5 rounded-2xl flex items-center justify-between shadow-[0_0_30px_rgba(16,185,129,0.2)]">
                        <div className="flex flex-col gap-2">
                            <span className="text-emerald-400 font-bold text-xs uppercase tracking-widest flex items-center gap-2">
                                <Brain className="w-4 h-4" /> <span>TOP PICK IA</span>
                            </span>
                            <span className="text-white font-black text-2xl tracking-tight">{bestPick.label}</span>
                        </div>

                        {/* Kelly Sizing Gauge */}
                        {bestPick.kelly_size !== undefined && bestPick.kelly_size > 0 && (
                            <div className="flex flex-col items-center justify-center mr-4">
                                <div className="relative w-16 h-16 flex items-center justify-center">
                                    <svg className="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
                                        <path
                                            className="text-slate-700"
                                            strokeWidth="4"
                                            stroke="currentColor"
                                            fill="none"
                                            d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                                        />
                                        <path
                                            className={`${bestPick.kelly_size > 3 ? 'text-emerald-400 drop-shadow-[0_0_8px_rgba(52,211,153,0.8)]' : bestPick.kelly_size > 1.5 ? 'text-cyan-400' : 'text-amber-400'}`}
                                            strokeDasharray={`${Math.min(100, (bestPick.kelly_size / 5) * 100)}, 100`}
                                            strokeWidth="4"
                                            strokeLinecap="round"
                                            stroke="currentColor"
                                            fill="none"
                                            d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                                        />
                                    </svg>
                                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                                        <span className="text-[10px] font-bold text-white">{bestPick.kelly_size.toFixed(1)}%</span>
                                    </div>
                                </div>
                                <span className="text-[9px] font-bold text-slate-400 uppercase mt-1 tracking-widest">Mise Kelly</span>
                            </div>
                        )}

                        <div className="flex flex-col items-end gap-1.5">
                            <span className="text-2xl font-mono text-emerald-400 font-black px-3 py-1 bg-emerald-950/40 rounded-xl border border-emerald-500/30">
                                @{bestPick.odd.toFixed(2)}
                            </span>
                            <span className="text-emerald-500 font-bold text-sm px-2 py-0.5 rounded-md bg-emerald-500/10">
                                +{(bestPick.edge * 100).toFixed(1)}% Edge
                            </span>
                        </div>
                    </div>
                )}

                {match.syndicate_report?.engine_vs_syndicate && (
                    <div className="mt-6 rounded-2xl border border-slate-700/80 bg-slate-900/60 p-4 md:p-5">
                        <div className="flex items-center gap-2 mb-3">
                            <Activity className="w-4 h-4 text-sky-400" />
                            <span className="text-[11px] font-black uppercase tracking-[0.2em] text-sky-300">
                                Moteur (analyste) vs Syndicat (trader)
                            </span>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                            <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-2">
                                <div className="text-[10px] font-bold uppercase text-slate-500">Moteur — croyance 1X2</div>
                                <div className="text-white font-semibold">
                                    {match.syndicate_report.engine_vs_syndicate.engine_label ?? match.syndicate_report.engine_opinion_label ?? "—"}
                                </div>
                                {match.syndicate_report.engine_vs_syndicate.engine_proba != null && (
                                    <div className="text-slate-400 text-xs">
                                        p ≈ {(match.syndicate_report.engine_vs_syndicate.engine_proba * 100).toFixed(1)}%
                                        {match.syndicate_report.engine_vs_syndicate.engine_edge != null && (
                                            <span className="ml-2 text-emerald-400/90">
                                                edge 1X2 {(match.syndicate_report.engine_vs_syndicate.engine_edge * 100).toFixed(2)}%
                                            </span>
                                        )}
                                    </div>
                                )}
                                <div className="text-[10px] text-slate-500">
                                    SSI {typeof match.ssi_score === "number" ? match.ssi_score : "—"}
                                </div>
                            </div>
                            <div className="rounded-xl bg-slate-950/60 border border-slate-800 p-4 space-y-2">
                                <div className="text-[10px] font-bold uppercase text-slate-500">Syndicat — exécution</div>
                                <div className="text-white font-semibold">
                                    {match.syndicate_report.engine_vs_syndicate.trader_best_pick ?? "—"}
                                </div>
                                <div className="text-slate-400 text-xs">
                                    Edge détecté {(match.syndicate_report.engine_vs_syndicate.trader_edge_decimal * 100).toFixed(2)}% ·{" "}
                                    <span
                                        className={
                                            match.syndicate_report.engine_vs_syndicate.market_action === "ALIGNED"
                                                ? "text-emerald-400"
                                                : match.syndicate_report.engine_vs_syndicate.market_action === "CONTRADICTION"
                                                  ? "text-rose-400"
                                                  : "text-slate-300"
                                        }
                                    >
                                        {match.syndicate_report.engine_vs_syndicate.market_action}
                                    </span>
                                </div>
                                <div className="text-[10px] text-slate-500">
                                    Décision:{" "}
                                    <span
                                        className={
                                            match.syndicate_report.engine_vs_syndicate.final_decision === "BET"
                                                ? "text-emerald-400 font-bold"
                                                : "text-slate-400 font-bold"
                                        }
                                    >
                                        {match.syndicate_report.engine_vs_syndicate.final_decision}
                                    </span>
                                    {match.syndicate_report.outcome_family_veto && (
                                        <span className="block mt-1 text-amber-400">Veto: moteur 1X2 vs steamers</span>
                                    )}
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {match.steamer_data &&
                    (match.steamer_data.do_not_chase?.home ||
                        match.steamer_data.do_not_chase?.draw ||
                        match.steamer_data.do_not_chase?.away ||
                        (match.steamer_data.do_not_chase?.notes?.length ?? 0) > 0 ||
                        match.steamer_data.velocity_home_per_hr != null ||
                        match.steamer_data.velocity_draw_per_hr != null ||
                        match.steamer_data.velocity_away_per_hr != null ||
                        match.steamer_data.extrapolated_odd_30m_home != null ||
                        match.steamer_data.extrapolated_odd_30m_draw != null ||
                        match.steamer_data.extrapolated_odd_30m_away != null) && (
                    <div className="mt-6 rounded-2xl border border-violet-800/60 bg-violet-950/25 p-4 md:p-5 space-y-4">
                        <div className="flex items-center gap-2">
                            <Gauge className="w-4 h-4 text-violet-400" />
                            <span className="text-[11px] font-black uppercase tracking-[0.2em] text-violet-300">
                                Timing marché (extrapolation & garde)
                            </span>
                        </div>
                        {(match.steamer_data.do_not_chase?.home ||
                            match.steamer_data.do_not_chase?.draw ||
                            match.steamer_data.do_not_chase?.away) && (
                            <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 px-4 py-3 flex gap-3">
                                <ShieldAlert className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                                <div className="min-w-0">
                                    <div className="text-[10px] font-black uppercase text-rose-300 tracking-wider mb-1">
                                        Ne pas chasser le prix
                                    </div>
                                    <p className="text-xs text-rose-100/90 leading-relaxed">
                                        Forte baisse vs ouverture et cote actuelle sous la fair value du modèle : la value a
                                        probablement déjà été prise par le marché.
                                    </p>
                                    <ul className="mt-2 text-[11px] text-rose-200/80 list-disc pl-4 space-y-0.5">
                                        {match.steamer_data.do_not_chase?.home && (
                                            <li>
                                                <span className="font-bold text-rose-200">1</span> — éviter de poursuivre
                                            </li>
                                        )}
                                        {match.steamer_data.do_not_chase?.draw && (
                                            <li>
                                                <span className="font-bold text-rose-200">X</span> — éviter de poursuivre
                                            </li>
                                        )}
                                        {match.steamer_data.do_not_chase?.away && (
                                            <li>
                                                <span className="font-bold text-rose-200">2</span> — éviter de poursuivre
                                            </li>
                                        )}
                                    </ul>
                                    {(match.steamer_data.do_not_chase?.notes?.length ?? 0) > 0 && (
                                        <p className="mt-2 text-[10px] text-slate-400 italic">
                                            {match.steamer_data.do_not_chase?.notes?.join(" · ")}
                                        </p>
                                    )}
                                </div>
                            </div>
                        )}
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                            {(
                                [
                                    {
                                        label: "Local (1)",
                                        v: match.steamer_data.velocity_home_per_hr,
                                        ex: match.steamer_data.extrapolated_odd_30m_home,
                                    },
                                    {
                                        label: "Nul (X)",
                                        v: match.steamer_data.velocity_draw_per_hr,
                                        ex: match.steamer_data.extrapolated_odd_30m_draw,
                                    },
                                    {
                                        label: "Visiteur (2)",
                                        v: match.steamer_data.velocity_away_per_hr,
                                        ex: match.steamer_data.extrapolated_odd_30m_away,
                                    },
                                ] as const
                            ).map((row) => (
                                <div
                                    key={row.label}
                                    className="rounded-lg bg-slate-950/50 border border-slate-800/80 p-3 space-y-1.5"
                                >
                                    <div className="text-[10px] font-bold uppercase text-slate-500">{row.label}</div>
                                    <div className="flex items-center gap-1.5 text-white font-mono">
                                        {row.v != null ? (
                                            <>
                                                {row.v < 0 ? (
                                                    <TrendingDown className="w-3.5 h-3.5 text-amber-400" />
                                                ) : row.v > 0 ? (
                                                    <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
                                                ) : null}
                                                <span>
                                                    {row.v > 0 ? "+" : ""}
                                                    {row.v.toFixed(3)} / h
                                                </span>
                                            </>
                                        ) : (
                                            <span className="text-slate-500">Pente —</span>
                                        )}
                                    </div>
                                    <div className="text-[10px] text-slate-400">
                                        Extrapol. ~30 min :{" "}
                                        <span className="text-violet-300 font-mono">
                                            {row.ex != null ? `@${row.ex.toFixed(2)}` : "—"}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {match.syndicate_report && (
                    <div className={`mt-6 rounded-2xl border-2 overflow-hidden shadow-2xl transition-all duration-500 ${
                        match.syndicate_report.final_decision === 'BET' || (match.syndicate_report.decision.startsWith('BET') && !match.syndicate_report.decision.includes('NO BET'))
                        ? 'border-emerald-500/50 bg-slate-900/90 shadow-emerald-500/10' 
                        : 'border-slate-700 bg-slate-900/40 opacity-80'
                    }`}>
                        {/* Header Section */}
                        <div className={`px-5 py-3 flex items-center justify-between ${
                            match.syndicate_report.final_decision === 'BET' || (match.syndicate_report.decision.startsWith('BET') && !match.syndicate_report.decision.includes('NO BET')) ? 'bg-emerald-500/10' : 'bg-slate-800/50'
                        }`}>
                            <div className="flex items-center gap-2">
                                <Briefcase className={`w-4 h-4 ${match.syndicate_report.final_decision === 'BET' || (match.syndicate_report.decision.startsWith('BET') && !match.syndicate_report.decision.includes('NO BET')) ? 'text-emerald-400' : 'text-slate-400'}`} />
                                <span className={`text-[11px] font-black uppercase tracking-[0.2em] ${
                                    match.syndicate_report.final_decision === 'BET' || (match.syndicate_report.decision.startsWith('BET') && !match.syndicate_report.decision.includes('NO BET')) ? 'text-emerald-400' : 'text-slate-400'
                                }`}>
                                    RAPPORT SYNDICAT ELITE
                                </span>
                            </div>
                            <div className="flex items-center gap-2">
                                <span className="text-[10px] text-slate-500 font-bold uppercase">Signal:</span>
                                <span className={`text-[10px] font-black px-2 py-0.5 rounded border flex items-center gap-1.5 ${
                                    (match.syndicate_report.market_action || '') === 'ALIGNED' || match.syndicate_report.market_signal === 'Sharp (Aligned)' ? 'bg-emerald-500/20 border-emerald-500/30 text-emerald-400' :
                                    (match.syndicate_report.market_action || '').includes('Elite') || (match.syndicate_report.market_signal || '').includes('Elite') ? 'bg-amber-500/20 border-amber-500/30 text-amber-400' :
                                    (match.syndicate_report.market_action || '') === 'CONTRADICTION' || match.syndicate_report.market_signal === 'Against (Contradiction)' ? 'bg-rose-500/20 border-rose-500/30 text-rose-400' :
                                    'bg-slate-800 border-slate-700 text-slate-400'
                                }`}>
                                    {(match.syndicate_report.market_action || '').includes('Elite') || (match.syndicate_report.market_signal || '').includes('Elite') ? <Zap className="w-3 h-3" /> : null}
                                    {match.syndicate_report.market_action || match.syndicate_report.market_signal}
                                </span>
                            </div>

                        </div>

                        {/* Content Grid */}
                        <div className="p-5 grid grid-cols-1 md:grid-cols-2 gap-6">
                            {/* Left: Decision & Odds */}
                            <div className="flex flex-col gap-4">
                                <div className="flex items-center justify-between">
                                    <div className="flex flex-col">
                                        <span className="text-slate-500 text-[10px] font-bold uppercase mb-1">Décision Finale</span>
                                        <div className="flex items-center gap-3">
                                            <span className={`text-4xl font-black ${
                                                match.syndicate_report.decision.includes('BET') && !match.syndicate_report.decision.includes('NO BET')
                                                    ? 'text-white' 
                                                    : 'text-slate-500'
                                            }`}>
                                                {match.syndicate_report.decision}
                                            </span>
                                            {match.syndicate_report.decision.includes('BET') && !match.syndicate_report.decision.includes('NO BET') && (
                                                <div className="flex animate-pulse">
                                                    <CheckCircle2 className="w-8 h-8 text-emerald-500" />
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                    {match.syndicate_report.decision.includes('BET') && !match.syndicate_report.decision.includes('NO BET') && (
                                        <div className="text-right">
                                            <div className="text-[10px] text-slate-500 font-bold uppercase mb-1">Mise Recommandée</div>
                                            <div className="text-2xl font-black text-emerald-400">
                                                {match.syndicate_report.kelly_stake?.toFixed(1) || "1.0"}%
                                            </div>
                                            <div className="text-[9px] text-slate-400 font-medium">Fraction: 0.25 Kelly</div>
                                        </div>
                                    )}
                                </div>

                                {match.syndicate_report.decision.includes('BET') && !match.syndicate_report.decision.includes('NO BET') && (
                                    <div className="bg-slate-800/80 rounded-xl p-4 border border-emerald-500/20">
                                        <div className="flex justify-between items-start mb-2">
                                            <div className="flex items-center gap-2">
                                                <span className="text-emerald-400/80 text-[10px] font-bold uppercase tracking-widest">{match.syndicate_report.best_market}</span>
                                                {match.syndicate_report.is_calibrated && (
                                                    <span className="bg-emerald-500/20 text-emerald-400 text-[8px] font-black px-1.5 py-0.5 rounded border border-emerald-500/30 flex items-center gap-1 animate-pulse">
                                                        <Zap className="w-2 h-2" /> ALPHA CALIBRÉ
                                                    </span>
                                                )}
                                            </div>
                                            <span className="text-2xl font-mono text-white font-black">@{match.syndicate_report.odd.toFixed(2)}</span>
                                        </div>
                                        <div className="text-white font-black text-xl mb-3">{match.syndicate_report.best_pick}</div>
                                        <div className="grid grid-cols-2 gap-4 border-t border-slate-700/50 pt-3">
                                            <div>
                                                <div className="text-slate-500 text-[9px] font-bold uppercase mb-1">Espérance (EV)</div>
                                                <div className="flex items-baseline gap-1">
                                                    <span className="text-lg font-black text-emerald-400">+{match.syndicate_report.ev}%</span>
                                                    {match.syndicate_report.is_calibrated && match.syndicate_report.min_edge_applied !== undefined && (
                                                        <span className="text-[8px] text-slate-500 font-bold">(Seuil: {(match.syndicate_report.min_edge_applied * 100).toFixed(0)}%)</span>
                                                    )}
                                                </div>
                                            </div>
                                            <div>
                                                <div className="text-slate-500 text-[9px] font-bold uppercase mb-1">Confiance</div>
                                                <div className="text-lg font-black text-white">{match.syndicate_report.confidence}%</div>
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Right: Reasoning & Risks */}
                            <div className="space-y-4">
                                <div>
                                    <span className="text-slate-400 text-[10px] font-bold uppercase tracking-widest flex items-center gap-2 mb-2">
                                        <Info className="w-3 h-3 text-emerald-500" /> RAISONNEMENT COLLÉGIAL
                                    </span>
                                    <ul className="space-y-1.5">
                                        {match.syndicate_report.reasoning.map((r, i) => (
                                            <li key={i} className="text-[11px] text-slate-300 flex items-start gap-2">
                                                <span className="mt-1 w-1 h-1 rounded-full bg-emerald-500 shrink-0" />
                                                {r}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                                {match.syndicate_report.risk_factors.length > 0 && (
                                    <div className="mt-4 pt-4 border-t border-slate-800">
                                        <span className="text-slate-400 text-[10px] font-bold uppercase tracking-widest flex items-center gap-2 mb-2">
                                            <AlertTriangle className="w-3 h-3 text-amber-500" /> FACTEURS DE RISQUE
                                        </span>
                                        <ul className="space-y-1.5">
                                            {match.syndicate_report.risk_factors.map((rf, i) => (
                                                <li key={i} className="text-[11px] text-slate-400 italic flex items-start gap-2">
                                                    <span className="mt-1 w-1 h-1 rounded-full bg-amber-600 shrink-0" />
                                                    {rf}
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                )}

                                {match.syndicate_report.all_scanned && match.syndicate_report.all_scanned.length > 0 && (
                                    <div className="mt-4 pt-4 border-t border-slate-800/80">
                                        <span className="text-slate-400 text-[10px] font-bold uppercase tracking-widest flex items-center gap-2 mb-3">
                                            <Activity className="w-3 h-3 text-cyan-400" /> OPPORTUNITÉS SCANNÉES (MARKET TRIAGE)
                                        </span>
                                        <div className="space-y-2">
                                            {match.syndicate_report.all_scanned.slice(0, 4).map((opt, i) => (
                                                <div key={i} className="flex items-center justify-between bg-slate-800/40 p-2 rounded-lg border border-slate-700/50 hover:bg-slate-800/60 transition-colors">
                                                    <div className="flex flex-col">
                                                        <span className="text-white text-[11px] font-bold">{opt.type}</span>
                                                        <span className="text-[9px] text-slate-500">Prob: {(opt.prob * 100).toFixed(1)}%</span>
                                                    </div>
                                                    <div className="flex items-center gap-3">
                                                        <span className="text-cyan-400 font-mono text-[11px] font-black">@{opt.odds.toFixed(2)}</span>
                                                        <span className={`text-[9px] font-black px-1.5 py-0.5 rounded ${opt.edge > 0.05 ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-slate-700/50 text-slate-400 border border-slate-600/30'}`}>
                                                            {opt.edge > 0 ? '+' : ''}{(opt.edge * 100).toFixed(1)}% EV
                                                        </span>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}

                {match.strategy_score && (
                    <div className="mt-6 bg-gradient-to-br from-pink-900/40 to-slate-900 border border-pink-500/30 p-5 rounded-2xl shadow-[0_0_20px_rgba(236,72,153,0.15)] relative overflow-hidden group">
                        <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 transition-transform">
                            <Zap className="w-12 h-12 text-pink-400" />
                        </div>
                        <div className="flex items-center gap-2 mb-4">
                            <div className="bg-pink-500 p-1.5 rounded-lg">
                                <Zap className="w-4 h-4 text-white" />
                            </div>
                            <span className="text-pink-400 font-black text-[11px] uppercase tracking-[0.2em]">
                                ALPHA STRATAGEM CONFIDENCE
                            </span>
                        </div>
                        
                        <div className="grid grid-cols-2 gap-6">
                            <div className="flex flex-col gap-1">
                                <span className="text-slate-400 text-[10px] font-bold uppercase tracking-wider">Fiabilité Historique</span>
                                <div className="flex items-baseline gap-2">
                                    <span className="text-3xl font-black text-white">{match.strategy_score.confidence}%</span>
                                    <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${match.strategy_score.volatility === 'low' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-amber-500/20 text-amber-400'}`}>
                                        {match.strategy_score.volatility.toUpperCase()}
                                    </span>
                                </div>
                            </div>
                            <div className="flex flex-col gap-2 justify-center">
                                <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                                    <div 
                                        className="h-full bg-gradient-to-r from-pink-600 to-pink-400 rounded-full transition-all duration-1000" 
                                        style={{ width: `${match.strategy_score.confidence}%` }} 
                                    />
                                </div>
                                <p className="text-[9px] text-pink-200/60 italic leading-tight">
                                    {match.strategy_score.confidence > 70 
                                        ? "Poids stratégique élevé : Corrélation historique forte détectée." 
                                        : "Prudence suggérée : Volatilité structurelle identifiée via Chaos Index."}
                                </p>
                            </div>
                        </div>

                        <div className="mt-4 grid grid-cols-3 gap-2 border-t border-pink-500/10 pt-4">
                            <div className="text-center">
                                <div className="text-[8px] text-slate-500 font-bold uppercase mb-1">Poids Ligue</div>
                                <div className="text-xs font-black text-slate-300">x{match.strategy_score.league_weight.toFixed(2)}</div>
                            </div>
                            <div className="text-center">
                                <div className="text-[8px] text-slate-500 font-bold uppercase mb-1">Impact Chaos</div>
                                <div className="text-xs font-black text-pink-400">-{match.strategy_score.chaos_impact}%</div>
                            </div>
                            <div className="text-center">
                                <div className="text-[8px] text-slate-500 font-bold uppercase mb-1">Score Alpha</div>
                                <div className="text-xs font-black text-white">{match.strategy_score.alpha_score}</div>
                            </div>
                        </div>
                    </div>
                )}

                {match.match_narrative && (
                    <div className="mt-4 bg-indigo-950/30 border border-indigo-500/30 p-4 rounded-xl flex flex-col gap-2 relative overflow-hidden">
                        <div className="absolute -right-4 -bottom-4 opacity-5">
                            <Brain className="w-24 h-24 text-indigo-400" />
                        </div>
                        <div className="flex items-center gap-2 mb-1">
                            <Brain className="w-4 h-4 text-indigo-400" />
                            <span className="text-indigo-400 font-bold text-[11px] uppercase tracking-widest">
                                Analyse Narrative IA
                            </span>
                        </div>
                        <p className="text-sm text-indigo-100/80 leading-relaxed relative z-10">
                            {match.match_narrative}
                        </p>
                    </div>
                )}

                {match.nn_market_signals && (
                    <div className="mt-4 bg-cyan-950/20 border border-cyan-500/30 p-4 rounded-xl relative overflow-hidden group">
                        <div className="absolute top-0 right-0 p-3 opacity-10 group-hover:scale-110 transition-transform">
                            <Gauge className="w-12 h-12 text-cyan-400" />
                        </div>
                        <div className="flex items-center gap-2 mb-3">
                            <span className="flex h-2 w-2 rounded-full bg-cyan-500 animate-pulse" />
                            <span className="text-cyan-400 font-bold text-[11px] uppercase tracking-widest flex items-center gap-2">
                                INTELLIGENCE MARCHÉ NEURONALE
                            </span>
                        </div>
                        <div className="flex items-center gap-6">
                            <div className="flex flex-col gap-1">
                                <span className="text-slate-400 text-[10px] font-bold uppercase">Confiance IA</span>
                                <span className="text-2xl font-black text-white">{((match.nn_market_signals?.confidence || 0) * 100).toFixed(1)}%</span>
                            </div>
                            <div className="flex-1">
                                <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                                    <div 
                                        className="h-full bg-gradient-to-r from-cyan-600 to-cyan-400 rounded-full transition-all duration-1000" 
                                        style={{ width: `${(match.nn_market_signals?.confidence || 0) * 100}%` }} 
                                    />
                                </div>
                                <p className="text-[10px] text-cyan-200/60 mt-2 italic">
                                    {(match.nn_market_signals?.confidence || 0) > 0.7 
                                        ? "Signal de confiance élevé détecté sur les flux financiers." 
                                        : "Analyse en cours : patterns de marché modérés."}
                                </p>
                            </div>
                        </div>
                    </div>
                )}

                {/* Market Intelligence Sidebar Area */}
                <MarketHistoryTimeline fixtureId={String(match.id)} />
            </div>

            <div className="space-y-6">
                {/* Principaux Marchés 1X2 */}
                <section>
                    <h3 className="text-[10px] font-bold text-gray-500 mb-3 uppercase tracking-widest flex items-center gap-2">
                        Résultat Final (1X2) <span className="w-full h-px bg-gray-800 flex-1 ml-2"></span>
                    </h3>
                    <div className="grid gap-3" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))' }}>
                        {PROB_KEYS.map(({ key, label }) => {
                            const proba = match.proba || match.ai_probabilities;
                            const prob = proba?.[key] ?? 0;
                            const odd = match.odds?.[key] ?? 1;
                            const edge = prob * odd - 1;
                            const isValue = checkValueBet(prob, odd, valueThreshold);
                            const dnc =
                                key === "home_win"
                                    ? match.steamer_data?.do_not_chase?.home
                                    : key === "away_win"
                                      ? match.steamer_data?.do_not_chase?.away
                                      : match.steamer_data?.do_not_chase?.draw;
                            return (
                                <div key={key} className={`bg-gradient-to-br from-slate-900 to-slate-800 rounded-xl p-4 border shadow-xl flex flex-col gap-3 relative transition-all duration-300 ${isValue ? 'border-cyan-500/60 shadow-[0_0_20px_rgba(6,182,212,0.3)] scale-[1.02]' : 'border-slate-700'} ${dnc ? "ring-1 ring-rose-500/35" : ""}`}>
                                    <div className="flex justify-between items-start">
                                        <span className="text-slate-400 text-[10px] font-bold uppercase">{label}</span>
                                        <div className="flex flex-col items-end gap-1">
                                            {dnc && (
                                                <span className="text-[9px] font-bold uppercase text-rose-400 bg-rose-500/15 px-1.5 py-0.5 rounded border border-rose-500/30">
                                                    Ne pas chasser
                                                </span>
                                            )}
                                        <span className="text-xs font-mono text-indigo-400 font-bold bg-indigo-500/10 px-2 py-0.5 rounded border border-indigo-500/30">
                                            @{odd.toFixed(2)}
                                        </span>
                                        </div>
                                    </div>
                                    <div className="flex flex-col gap-1">
                                        <div className="flex items-end gap-2">
                                            <span className="text-3xl font-black text-white">{(prob * 100).toFixed(1)}%</span>
                                            {match.steamer_data && (
                                                <OddsMovement drop={
                                                    key === "home_win" ? match.steamer_data.drop_home : 
                                                    key === "away_win" ? match.steamer_data.drop_away : 
                                                    match.steamer_data.drop_draw
                                                } />
                                            )}
                                        </div>
                                        <ValueBadge isValue={isValue} edge={edge} />
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </section>

                {/* Marchés Buts & Over/Under */}
                <section>
                    <div className="flex items-center justify-between mb-3 mt-6">
                        <h3 className="text-[10px] font-bold text-amber-500/80 uppercase tracking-widest flex items-center gap-2">
                            Sniper Goals V2 (Strategic O/U) <span className="w-24 h-px bg-amber-900/30 ml-2"></span>
                        </h3>
                        {match.gsi_score !== undefined && (
                            <div className="flex items-center gap-2 bg-amber-500/10 px-2 py-1 rounded-md border border-amber-500/20">
                                <span className="text-[9px] font-black text-amber-500 uppercase tracking-tighter">GSI Synergy</span>
                                <div className="h-1.5 w-16 bg-slate-800 rounded-full overflow-hidden">
                                    <div 
                                        className="h-full bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.6)]" 
                                        style={{ width: `${match.gsi_score}%` }} 
                                    />
                                </div>
                                <span className="text-[10px] font-black text-white">{match.gsi_score}</span>
                            </div>
                        )}
                    </div>
                    
                    {match.recommended_total && (
                        <div className="mb-4 animate-in fade-in slide-in-from-right-4 duration-500">
                             <div className="bg-gradient-to-r from-amber-600/10 via-amber-500/5 to-transparent border-l-4 border-amber-500 p-4 rounded-r-xl flex items-center justify-between shadow-lg">
                                <div className="flex flex-col gap-1">
                                    <span className="text-amber-500 font-bold text-[10px] uppercase tracking-[0.2em] flex items-center gap-2">
                                        <Brain className="w-3 h-3" /> MEILLEURE VALUE SUR TOTAL
                                    </span>
                                    <span className="text-white font-black text-xl">{match.recommended_total.label}</span>
                                </div>
                                <div className="flex items-center gap-3">
                                    <div className="flex flex-col items-end">
                                        <span className="text-amber-400 font-mono font-bold">@{(match.recommended_total.odd).toFixed(2)}</span>
                                        <span className="text-[10px] text-amber-500/80 font-bold">+{(match.recommended_total.edge * 100).toFixed(1)}% Edge</span>
                                    </div>
                                    <div className="bg-amber-500 text-slate-900 px-3 py-1.5 rounded-lg font-black text-sm shadow-[0_0_15px_rgba(245,158,11,0.4)]">
                                        {(match.recommended_total.prob * 100).toFixed(1)}%
                                    </div>
                                </div>
                             </div>
                        </div>
                    )}

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                        <StatCard title="B.T.T.S. (Les 2 marquent)" prob={match.btts ?? 0} odd={match.odds?.btts_yes ?? 1} threshold={valueThreshold} />
                        <StatCard title="Over 0.5 (Match non nul)" prob={match.over05 ?? 0} odd={match.odds?.over05 ?? 1} threshold={valueThreshold} />
                        <StatCard title="Over 1.5 Goals" prob={match.over15 ?? 0} odd={match.odds?.over15 ?? 1} threshold={valueThreshold} />
                        <StatCard title="Over 5.5 Goals" prob={match.over55 ?? 0} odd={match.odds?.over55 ?? 1} threshold={valueThreshold} />
                        <StatCard title="Under 5.5 Goals" prob={match.under55 ?? 0} odd={match.odds?.under55 ?? 1} threshold={valueThreshold} />
                        <div className="flex flex-col gap-1">
                            <StatCard title="Under 2.5 Goals" prob={match.under25 ?? 0} odd={match.odds?.under25 ?? 1} threshold={valueThreshold} />
                            {match.steamer_data && (
                                <div className="px-2">
                                    <OddsMovement drop={match.steamer_data.drop_under25} label="Move U2.5" />
                                </div>
                            )}
                        </div>
                        <div className="flex flex-col gap-1">
                             <StatCard title="Over 2.5 Goals" prob={match.over25 ?? 0} odd={match.odds?.over25 ?? 1} threshold={valueThreshold} />
                             {match.steamer_data && (
                                <div className="px-2">
                                    <OddsMovement drop={match.steamer_data.drop_over25} label="Move O2.5" />
                                </div>
                            )}
                        </div>
                    </div>
                </section>

                <section>
                    <h3 className="text-[10px] font-bold text-violet-400 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                        Corners & Intensité Offensive <span className="w-full h-px bg-violet-900/30 flex-1 ml-2"></span>
                    </h3>
                    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                        <div className="space-y-2">
                            <StatCard title="Over 8.5 Corners" prob={match.corners?.over_8_5 ?? 0} odd={1.5} threshold={valueThreshold} />
                            <StatCard title="Under 8.5 Corners" prob={match.corners?.under_8_5 ?? 0} odd={2.5} threshold={valueThreshold} />
                        </div>
                        <div className="space-y-2">
                            <StatCard title="Over 9.5 Corners" prob={match.corners?.over_9_5 ?? 0} odd={match.odds?.corners_over_9_5 ?? 1.85} threshold={valueThreshold} />
                            <StatCard title="Under 9.5 Corners" prob={match.corners?.under_9_5 ?? 0} odd={match.odds?.corners_under_9_5 ?? 1.85} threshold={valueThreshold} />
                        </div>
                        <div className="space-y-2">
                            <StatCard title="Over 10.5 Corners" prob={match.corners?.over_10_5 ?? 0} odd={2.3} threshold={valueThreshold} />
                            <StatCard title="Under 10.5 Corners" prob={match.corners?.under_10_5 ?? 0} odd={1.6} threshold={valueThreshold} />
                        </div>
                        <div className="bg-slate-900/50 rounded-xl p-4 border border-violet-500/20 flex flex-col justify-center items-center gap-1 h-full">
                            <span className="text-slate-400 text-[10px] font-bold uppercase">Moyenne Corners</span>
                            <span className="text-3xl font-black text-violet-400">{match.corners?.expected_total?.toFixed(1) ?? "10.0"}</span>
                        </div>
                    </div>
                </section>

                {/* Marchés Sécurisés & Double Chance */}
                <section>
                    <h3 className="text-[10px] font-bold text-sky-500 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                        Marchés Sécurisés (Double Chance & DNB) <span className="w-full h-px bg-sky-900/30 flex-1 ml-2"></span>
                    </h3>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {(() => {
                            const proba = match.proba || match.ai_probabilities;
                            return (
                                <>
                                    <StatCard title="Victoire Nul (1X)" prob={proba?.dc_1x ?? 0} odd={match.odds?.dc_1x ?? 1} threshold={valueThreshold} kelly={match.kelly_sizing?.dc_1x} />
                                    <StatCard title="Nul Visiteur (X2)" prob={proba?.dc_x2 ?? 0} odd={match.odds?.dc_x2 ?? 1} threshold={valueThreshold} kelly={match.kelly_sizing?.dc_x2} />
                                    <StatCard title="Local DNB" prob={proba?.dnb_home ?? 0} odd={match.odds?.dnb_home ?? 1} threshold={valueThreshold} kelly={match.kelly_sizing?.dnb_home} />
                                    <StatCard title="Visiteur DNB" prob={proba?.dnb_away ?? 0} odd={match.odds?.dnb_away ?? 1} threshold={valueThreshold} kelly={match.kelly_sizing?.dnb_away} />
                                </>
                            );
                        })()}
                    </div>
                </section>

                {/* Clean Sheets */}
                <section>
                    <h3 className="text-[10px] font-bold text-emerald-500 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                        Clean Sheets & Défense <span className="w-full h-px bg-emerald-900/30 flex-1 ml-2"></span>
                    </h3>
                    <div className="grid grid-cols-2 gap-3">
                        <StatCard title={`Clean Sheet ${match.home_team}`} prob={match.clean_sheet_home ?? 0} odd={match.odds?.clean_sheet_home ?? 1} threshold={valueThreshold} />
                        <StatCard title={`Clean Sheet ${match.away_team}`} prob={match.clean_sheet_away ?? 0} odd={match.odds?.clean_sheet_away ?? 1} threshold={valueThreshold} />
                    </div>
                </section>

                {match.monte_carlo && (
                    <section className="animate-in fade-in slide-in-from-top-2 duration-700">
                        <h3 className="text-[10px] font-bold text-indigo-400 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                            🎲 Monte Carlo Engine (10K Sims) <span className="w-full h-px bg-indigo-900/40 flex-1 ml-2"></span>
                        </h3>
                        <div className="bg-indigo-950/20 border border-indigo-500/20 rounded-xl p-4 overflow-hidden mb-4 relative shadow-lg">
                            <div className="grid grid-cols-2 gap-4 mb-4">
                                <div className="bg-slate-900/60 rounded-xl p-3 border border-indigo-500/30 flex flex-col gap-1 items-center justify-center shadow-inner">
                                    <span className="text-indigo-300 text-[10px] font-bold uppercase tracking-wider">Score Exact (Plus Fréquent)</span>
                                    <span className="text-white font-black text-3xl drop-shadow-[0_0_8px_rgba(99,102,241,0.8)]">{match.predicted_score?.full_time || match.monte_carlo?.predicted_score}</span>
                                </div>
                                <div className="bg-slate-900/60 rounded-xl p-3 border border-slate-700 flex flex-col gap-1 items-center justify-start shadow-inner overflow-hidden">
                                    <span className="text-slate-400 text-[10px] font-bold uppercase tracking-wider flex items-center gap-1">
                                        <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="lucide lucide-calculator text-indigo-400"><rect width="16" height="20" x="4" y="2" rx="2"/><line x1="8" x2="16" y1="6" y2="6"/><line x1="16" x2="16" y1="14" y2="18"/><path d="M16 10h.01"/><path d="M12 10h.01"/><path d="M8 10h.01"/><path d="M12 14h.01"/><path d="M8 14h.01"/><path d="M12 18h.01"/><path d="M8 18h.01"/></svg>
                                        Score Cloud Matrix (Top 15 Outcomes)
                                    </span>
                                    {match.monte_carlo?.top_15_scores ? (
                                        <div className="grid grid-cols-3 gap-1.5 w-full mt-3">
                                            {match.monte_carlo.top_15_scores.map((s: any, i: number) => (
                                                <div key={i} className={`flex justify-between items-center text-[10px] px-2 py-1.5 rounded border ${
                                                    i < 3 ? 'bg-indigo-500/20 border-indigo-500/40' : 'bg-slate-800/40 border-slate-700/50'
                                                }`}>
                                                    <span className={`font-black ${i < 3 ? 'text-white' : 'text-slate-300'}`}>{s.score}</span>
                                                    <span className="text-indigo-400 font-mono font-bold">{(s.probability * 100).toFixed(1)}%</span>
                                                </div>
                                            ))}
                                        </div>
                                    ) : (
                                        <div className="flex flex-col items-center justify-center py-6 w-full opacity-60">
                                            <div className="text-slate-500 font-medium text-xs italic animate-pulse mb-2">Alpha Convergence in Progress...</div>
                                            <div className="w-full h-1 bg-slate-800 rounded-full overflow-hidden">
                                                <div className="w-1/3 h-full bg-indigo-500 animate-[loading_1.5s_infinite]"></div>
                                            </div>
                                        </div>
                                    )}
                                </div>
                            </div>

                            {/* Basketball Simulation Specific View */}
                            {match.sport === 'basketball' && match.monte_carlo?.probabilities && (
                                <div className="mt-4 bg-slate-900/80 rounded-xl p-4 border border-cyan-500/30">
                                    <div className="flex items-center gap-2 mb-3">
                                        <Activity className="h-4 w-4 text-cyan-400" />
                                        <span className="text-[10px] font-black text-cyan-400 uppercase tracking-widest">Basketball Normal Distribution (NBA/Euroleague)</span>
                                    </div>
                                    <div className="grid grid-cols-2 gap-4">
                                        <div className="space-y-1">
                                            <div className="text-[9px] text-slate-500 font-bold uppercase">Expected Points ({match.home_team})</div>
                                            <div className="text-xl font-black text-white">{match.monte_carlo.home_exp?.toFixed(1) || '—'}</div>
                                        </div>
                                        <div className="space-y-1 text-right">
                                            <div className="text-[9px] text-slate-500 font-bold uppercase">Expected Points ({match.away_team})</div>
                                            <div className="text-xl font-black text-white">{match.monte_carlo.away_exp?.toFixed(1) || '—'}</div>
                                        </div>
                                    </div>
                                    <div className="mt-4 pt-4 border-t border-slate-800 flex justify-between items-center">
                                        <span className="text-[11px] text-slate-400">Winning Probability Index (WPI):</span>
                                        <div className="flex gap-4">
                                            <span className="text-cyan-400 font-black">1: {(match.monte_carlo.probabilities.home_win * 100).toFixed(1)}%</span>
                                            <span className="text-rose-400 font-black">2: {(match.monte_carlo.probabilities.away_win * 100).toFixed(1)}%</span>
                                        </div>
                                    </div>
                                </div>
                            )}

                            <div className="space-y-3">
                                <div className="flex justify-between items-center text-xs">
                                    <span className="text-slate-400">1X2 (Monte Carlo):</span>
                                    <div className="flex gap-3 font-mono">
                                        <span className="text-cyan-400">1: {(match.monte_carlo["1x2"].home * 100).toFixed(1)}%</span>
                                        <span className="text-amber-400">X: {(match.monte_carlo["1x2"].draw * 100).toFixed(1)}%</span>
                                        <span className="text-rose-400">2: {(match.monte_carlo["1x2"].away * 100).toFixed(1)}%</span>
                                    </div>
                                </div>
                                <div className="w-full h-1.5 bg-slate-800 rounded-full flex overflow-hidden">
                                    <div style={{ width: `${match.monte_carlo["1x2"].home * 100}%` }} className="bg-cyan-500 h-full"></div>
                                    <div style={{ width: `${match.monte_carlo["1x2"].draw * 100}%` }} className="bg-amber-500 h-full"></div>
                                    <div style={{ width: `${match.monte_carlo["1x2"].away * 100}%` }} className="bg-rose-500 h-full"></div>
                                </div>
                            </div>

                            {match.ht_ft_probs && (
                                <div className="mt-6 border-t border-indigo-500/20 pt-4">
                                    <span className="text-indigo-300 text-[10px] font-bold uppercase tracking-wider block mb-3">Probabilités Mi-temps / Fin de match (HT/FT)</span>
                                    <div className="grid grid-cols-3 gap-2">
                                        {Object.entries(match.ht_ft_probs)
                                            .sort(([, a], [, b]) => b - a)
                                            .slice(0, 6)
                                            .map(([combo, prob]) => (
                                                <div key={combo} className="bg-slate-900/40 border border-indigo-500/10 p-2 rounded flex flex-col items-center">
                                                    <span className="text-[10px] text-slate-500 font-bold">{combo}</span>
                                                    <span className="text-xs text-white font-black">{(prob * 100).toFixed(1)}%</span>
                                                </div>
                                            ))}
                                    </div>
                                </div>
                            )}
                        </div>
                    </section>
                )}

                {match.liveStatus &&
                    LIVE_PLAYING_STATUSES.has(match.liveStatus.status) &&
                    match.liveStatus.live_probs && (
                    <section className="animate-in fade-in slide-in-from-bottom-4 duration-700 delay-100 mt-6 pt-6 border-t border-rose-500/20">
                        <h3 className="text-[10px] font-bold text-rose-400/80 mb-3 uppercase tracking-widest flex items-center gap-2">
                            <Target className="w-3.5 h-3.5 text-rose-400" />
                            Live Engine (time-decay) <span className="w-full h-px bg-rose-900/30 flex-1 ml-2"></span>
                        </h3>
                        {match.liveStatus.live_probs.rest_xg && (
                            <p className="text-[10px] text-slate-400 mb-3">
                                xG restants estimés (modèle) :{" "}
                                <span className="text-cyan-300 font-mono">
                                    dom {match.liveStatus.live_probs.rest_xg.home.toFixed(2)}
                                </span>
                                {" · "}
                                <span className="text-rose-300 font-mono">
                                    ext {match.liveStatus.live_probs.rest_xg.away.toFixed(2)}
                                </span>
                            </p>
                        )}
                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-rose-950/30 p-3 rounded-xl border border-rose-500/20">
                                <span className="text-rose-200/60 text-[10px] uppercase font-bold block mb-2">1X2 Live</span>
                                <div className="flex justify-between text-xs font-mono font-medium">
                                    <span className="text-cyan-400">1: {(match.liveStatus.live_probs["1x2"].home * 100).toFixed(1)}%</span>
                                    <span className="text-amber-400">X: {(match.liveStatus.live_probs["1x2"].draw * 100).toFixed(1)}%</span>
                                    <span className="text-rose-400">2: {(match.liveStatus.live_probs["1x2"].away * 100).toFixed(1)}%</span>
                                </div>
                            </div>
                            <div className="bg-rose-950/30 p-3 rounded-xl border border-rose-500/20">
                                <span className="text-rose-200/60 text-[10px] uppercase font-bold block mb-2">Buts Live</span>
                                <div className="flex justify-between text-xs font-mono font-medium">
                                    <span className="text-emerald-400">+2.5: {(match.liveStatus.live_probs.goals.over_2_5 * 100).toFixed(1)}%</span>
                                    <span className="text-indigo-400">-2.5: {(match.liveStatus.live_probs.goals.under_2_5 * 100).toFixed(1)}%</span>
                                </div>
                            </div>
                        </div>
                    </section>
                )}
                {match.liveStatus &&
                    LIVE_PLAYING_STATUSES.has(match.liveStatus.status) &&
                    !match.liveStatus.live_probs && (
                    <section className="mt-6 pt-6 border-t border-slate-700/80">
                        <p className="text-[11px] text-slate-500 leading-relaxed">
                            Match en cours : les probas live (time-decay) apparaissent après une{" "}
                            <strong className="text-slate-400">analyse pré-match</strong> en cache pour ce
                            fixture (ouvrir / rafraîchir l’analyse du match).
                        </p>
                    </section>
                )}

                {match.tactical_dna && (match.tactical_dna.home || match.tactical_dna.away) && (
                    <section className="animate-in fade-in slide-in-from-bottom-4 duration-700 delay-200">
                        <h3 className="text-[10px] font-bold text-fuchsia-400/80 mb-3 uppercase tracking-widest flex items-center gap-2 mt-8">
                            ⚔️ Tactical DNA Radar <span className="w-full h-px bg-fuchsia-900/30 flex-1 ml-2"></span>
                        </h3>

                        <div className="bg-slate-900/80 rounded-2xl p-4 sm:p-6 border border-fuchsia-500/20 shadow-2xl relative overflow-hidden">
                            <div className="absolute top-0 right-0 p-4 opacity-5">
                                <Gauge className="w-32 h-32 text-fuchsia-500" />
                            </div>

                            <div className="h-[300px] w-full relative z-10">
                                {(() => {
                                    const h_dna = match.tactical_dna.home?.macro_indexes || { domination: 0, transition_danger: 0, tiki_taka_trap: 0 };
                                    const a_dna = match.tactical_dna.away?.macro_indexes || { domination: 0, transition_danger: 0, tiki_taka_trap: 0 };

                                    const radarData = [
                                        { subject: 'Domination', home: h_dna.domination, away: a_dna.domination, fullMark: 3 },
                                        { subject: 'Transition (Contre)', home: h_dna.transition_danger, away: a_dna.transition_danger, fullMark: 3 },
                                        { subject: 'Tiki-Taka', home: h_dna.tiki_taka_trap, away: a_dna.tiki_taka_trap, fullMark: 3 },
                                        { subject: 'Forme (Elo)', home: (match.h_stats?.form ?? 0) * 3, away: (match.a_stats?.form ?? 0) * 3, fullMark: 3 },
                                        { subject: 'Offensive Pwr', home: (match.h_stats?.goals_scored ?? 0) * 1.5, away: (match.a_stats?.goals_scored ?? 0) * 1.5, fullMark: 3 },
                                    ];

                                    return (
                                        <ResponsiveContainer width="100%" height="100%">
                                            <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                                                <PolarGrid stroke="#334155" />
                                                <PolarAngleAxis dataKey="subject" tick={{ fill: '#cbd5e1', fontSize: 10, fontWeight: 'bold' }} />
                                                <PolarRadiusAxis angle={30} domain={[0, 3]} tick={false} axisLine={false} />
                                                <RechartsTooltip
                                                    contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff' }}
                                                    itemStyle={{ fontWeight: 'bold' }}
                                                />
                                                <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                                                <Radar name={match.home_team} dataKey="home" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.3} strokeWidth={2} />
                                                <Radar name={match.away_team} dataKey="away" stroke="#d946ef" fill="#d946ef" fillOpacity={0.3} strokeWidth={2} />
                                            </RadarChart>
                                        </ResponsiveContainer>
                                    );
                                })()}
                            </div>
                        </div>
                    </section>
                )}

                {match.h_stats && match.a_stats && (
                    <section>
                        {((match.h_stats?.elite_xg_per_90 !== undefined) || (match.a_stats?.elite_xg_per_90 !== undefined)) && (
                            <section className="animate-in fade-in slide-in-from-top-2 duration-700">
                                <h3 className="text-[10px] font-bold text-cyan-400 mb-3 uppercase tracking-widest flex items-center gap-2">
                                    💎 FBref Elite Metrics (Garantie Pro) <span className="w-full h-px bg-cyan-900/30 flex-1 ml-2"></span>
                                </h3>
                                <div className="bg-cyan-900/10 border border-cyan-500/30 rounded-xl p-4 overflow-hidden mb-6 relative">
                                    <div className="absolute top-0 right-0 p-2 opacity-20">
                                        <Trophy className="h-12 w-12 text-cyan-400" />
                                    </div>
                                    <div className="space-y-5 relative z-10">
                                        <AdvancedStatBar
                                            label="xG Élite / 90min (FBref)"
                                            home={match.h_stats?.elite_xg_per_90 ?? 0}
                                            away={match.a_stats?.elite_xg_per_90 ?? 0}
                                            decimalPlaces={2}
                                        />
                                        <AdvancedStatBar
                                            label="xGA Élite (Défense / 90min)"
                                            home={match.h_stats?.elite_xga_per_90 ?? 0}
                                            away={match.a_stats?.elite_xga_per_90 ?? 0}
                                            decimalPlaces={2}
                                            inverseColors={true}
                                        />
                                        <div className="text-[9px] text-cyan-500/70 font-medium italic">
                                            * Ces données proviennent directement de FBref et servent de base de haute précision à notre algorithme de Poisson.
                                        </div>
                                    </div>
                                </div>
                            </section>
                        )}

                        <h3 className="text-[10px] font-bold text-gray-500 mb-3 uppercase tracking-widest flex items-center gap-2">
                            Advanced AI Stats <span className="w-full h-px bg-gray-800 flex-1 ml-2"></span>
                        </h3>
                        <div className="bg-gray-800/20 border border-gray-700/50 rounded-xl p-4 overflow-hidden mb-4">
                            <div className="space-y-4">
                                <AdvancedStatBar label="Possession Base" home={match.h_stats.possession} away={match.a_stats.possession} isPercent={true} />
                                <AdvancedStatBar label="Tirs Cadrés Historiques" home={match.h_stats.shots_on_target} away={match.a_stats.shots_on_target} />
                            </div>
                        </div>

                        {match.predicted_stats && (
                            <>
                                <h3 className="text-[10px] font-bold text-amber-500/80 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                                    Prédictions du Modèle (Poisson) <span className="w-full h-px bg-amber-900/30 flex-1 ml-2"></span>
                                </h3>
                                <div className="bg-amber-900/10 border border-amber-500/20 rounded-xl p-4 overflow-hidden">
                                    <div className="space-y-4">
                                        <AdvancedStatBar label="Buts Attendus (xG)" home={match.predicted_stats.expected_goals_home} away={match.predicted_stats.expected_goals_away} />
                                        <AdvancedStatBar label="Tirs Attendus (xSOT)" home={match.predicted_stats.predicted_shots_on_target_home} away={match.predicted_stats.predicted_shots_on_target_away} />

                                        {/* Multiplicateur de la ligue */}
                                        {match.predicted_stats.league_xg_multiplier && (
                                            <div className="pt-2 border-t border-amber-700/30 flex justify-between items-center">
                                                <span className="text-xs text-amber-500/80 font-semibold uppercase tracking-wider">Multiplicateur xG Global (DNA Ligue)</span>
                                                <span className="text-sm font-bold text-amber-400">x{match.predicted_stats.league_xg_multiplier.toFixed(2)}</span>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            </>
                        )}

                        {match.handicaps && (
                            <>
                                <h3 className="text-[10px] font-bold text-indigo-400/80 mb-3 uppercase tracking-widest flex items-center gap-2 mt-6">
                                    Asian Handicap (Victoire par 2 buts d&apos;écart) <span className="w-full h-px bg-indigo-900/30 flex-1 ml-2"></span>
                                </h3>
                                <section className="grid gap-3" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))' }}>
                                    <div className="bg-gray-800/40 rounded-xl p-3 border border-gray-700/60 shadow-lg flex flex-col gap-1 items-center justify-center">
                                        <span className="text-gray-400 text-[11px] font-semibold uppercase">{match.home_team} (-1.5)</span>
                                        <span className="text-white font-black text-base">{(match.handicaps.home_minus_1_5 * 100).toFixed(1)}%</span>
                                    </div>
                                    <div className="bg-gray-800/40 rounded-xl p-3 border border-gray-700/60 shadow-lg flex flex-col gap-1 items-center justify-center">
                                        <span className="text-gray-400 text-[11px] font-semibold uppercase">{match.away_team} (-1.5)</span>
                                        <span className="text-white font-black text-base">{(match.handicaps.away_minus_1_5 * 100).toFixed(1)}%</span>
                                    </div>
                                </section>
                            </>
                        )}
                    </section>
                )}
            </div>
        </div>
    );
}

const AdvancedStatBar = memo(({ label, home, away, isPercent = false, decimalPlaces = 1, inverseColors = false }: { label: string, home: number, away: number, isPercent?: boolean, decimalPlaces?: number, inverseColors?: boolean }) => {
    const total = home + away || 1;
    const homePc = (home / total) * 100;
    const awayPc = (away / total) * 100;

    return (
        <div>
            <div className="flex justify-between text-xs font-semibold text-gray-300 mb-1.5">
                <span className={inverseColors ? "text-rose-400" : "text-emerald-400"}>{home.toFixed(isPercent ? 1 : decimalPlaces)}{isPercent ? '%' : ''}</span>
                <span className="text-gray-500 uppercase tracking-wider text-[10px]">{label}</span>
                <span className={inverseColors ? "text-rose-400" : "text-emerald-400"}>{away.toFixed(isPercent ? 1 : decimalPlaces)}{isPercent ? '%' : ''}</span>
            </div>
            <div className="h-1.5 flex rounded-full overflow-hidden bg-gray-900 border border-slate-800/50 shadow-inner">
                <div className={inverseColors ? "bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.4)]" : "bg-indigo-500 shadow-[0_0_8px_rgba(99,102,241,0.4)]"} style={{ width: `${homePc}%` }} />
                <div className={inverseColors ? "bg-indigo-500 shadow-[0_0_8px_rgba(99,102,241,0.4)]" : "bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.4)]"} style={{ width: `${awayPc}%` }} />
            </div>
        </div>
    );
});
AdvancedStatBar.displayName = 'AdvancedStatBar';

const TacticalGauge = memo(({ label, value, max, isPercent = false, colorClass = "bg-indigo-500" }: { label: string, value: number, max: number, isPercent?: boolean, colorClass?: string }) => {
    // constrain percentage visually
    const pc = Math.min(100, Math.max(0, (value / max) * 100));

    return (
        <div>
            <div className="flex justify-between items-center text-[10px] font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                <span>{label}</span>
                <span className="text-white font-mono bg-slate-800 px-1.5 py-0.5 rounded border border-slate-700">
                    {isPercent ? `${(value * 100).toFixed(1)}%` : value.toFixed(2)}
                </span>
            </div>
            <div className="h-1.5 w-full bg-slate-800 rounded-full">
                <div className={`h-full rounded-full ${colorClass} transition-all duration-1000 ease-out`} style={{ width: `${pc}%` }} />
            </div>
        </div>
    );
});
TacticalGauge.displayName = 'TacticalGauge';

const ValueBadge = memo(({ isValue, edge }: { isValue: boolean, edge?: number }) => (
    <div className="flex flex-row gap-1 items-center bg-slate-900/40 rounded-md p-1 border border-slate-700/50 shrink-0 max-w-full overflow-hidden w-fit">
        <span className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase tracking-wider whitespace-nowrap shrink-0 ${isValue ? 'bg-cyan-500 text-slate-900 shadow-[0_0_12px_rgba(6,182,212,0.6)]' : 'bg-slate-800 text-slate-500 border border-slate-700'
            }`}>
            {isValue ? 'Value' : 'Pass'}
        </span>
        {isValue && edge !== undefined && (
            <span className="text-[9px] font-bold text-cyan-300 bg-cyan-900/40 px-1 rounded whitespace-nowrap truncate">+{(edge * 100).toFixed(1)}%</span>
        )}
    </div>
));
ValueBadge.displayName = 'ValueBadge';

const StatCard = memo(({ title, prob, odd, threshold, kelly }: { title: string; prob: number; odd: number; threshold: number; kelly?: number }) => {
    const edge = prob * odd - 1;
    const isValue = checkValueBet(prob, odd, threshold);
    return (
        <div className={`p-3 sm:p-4 rounded-xl flex flex-col gap-3 relative min-w-0 transition-all duration-300 shadow-lg ${isValue ? 'bg-gradient-to-br from-cyan-950 to-slate-900 border border-cyan-400/50 shadow-[0_0_20px_rgba(34,211,238,0.25)]' : 'bg-gradient-to-br from-slate-900 to-slate-800 border border-slate-700'}`}>
            <div className="flex flex-col gap-0.5 w-full">
                <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest truncate">{title}</span>
                <span className="text-[11px] sm:text-xs font-mono text-indigo-400 font-bold bg-indigo-500/10 px-1.5 py-0.5 rounded border border-indigo-500/30 w-fit">@{odd.toFixed(2)}</span>
            </div>
            <div className="flex flex-col gap-1 w-full z-10 mt-auto">
                <span className={`text-xl sm:text-2xl font-black leading-none ${isValue ? 'text-cyan-400 drop-shadow-[0_0_8px_rgba(34,211,238,0.6)]' : 'text-gray-200'}`}>{(prob * 100).toFixed(1)}%</span>
                <div className="flex flex-col gap-1 mt-1">
                    <div className="w-fit">
                        <ValueBadge isValue={isValue} edge={edge} />
                    </div>
                    {kelly !== undefined && kelly > 0 && (
                        <span className="text-[9px] bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-bold uppercase py-0.5 px-1.5 rounded mt-1 w-fit">
                            Mise: {kelly.toFixed(1)}% Bankroll
                        </span>
                    )}
                </div>
            </div>
        </div>
    );
});
StatCard.displayName = 'StatCard';

const OddsMovement = memo(({ drop, label }: { drop?: number; label?: string }) => {
    if (drop === undefined || Math.abs(drop) < 0.01) return null;
    const isDrop = drop > 0; // Positive drop means probability increased (odds dropped)
    
    return (
        <div className={`flex items-center gap-0.5 mb-1 px-1.5 py-0.5 rounded text-[10px] font-bold ${isDrop ? 'text-emerald-400 bg-emerald-500/10' : 'text-rose-400 bg-rose-500/10'}`}>
            {label && <span className="opacity-60 mr-1">{label}:</span>}
            {isDrop ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
            {isDrop ? '+' : ''}{(drop * 100).toFixed(1)}%
        </div>
    );
});
OddsMovement.displayName = 'OddsMovement';

const MarketHistoryTimeline = memo(({ fixtureId }: { fixtureId: string }) => {
    const [history, setHistory] = React.useState<any>(null);
    const [loading, setLoading] = React.useState(false);

    const fetchHistory = React.useCallback(async () => {
        setLoading(true);
        try {
            const res = await fetch(`${API_URL}/market/history/${fixtureId}`);
            const { json: data, rawText, status } = await readJsonSafe<any>(res);
            if (data === null) {
                throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
            }
            if (!data.error) setHistory(data);
        } catch (err) {
            console.error("Failed to fetch market history", err);
        } finally {
            setLoading(false);
        }
    }, [fixtureId]);

    if (!history) {
        return (
            <button 
                onClick={fetchHistory}
                disabled={loading}
                className="mt-4 w-full py-2 bg-slate-800/50 border border-slate-700 hover:bg-slate-800 rounded-lg text-xs font-bold text-slate-400 transition-colors uppercase tracking-widest flex items-center justify-center gap-2"
            >
                {loading ? <div className="w-3 h-3 border-2 border-slate-500 border-t-transparent rounded-full animate-spin" /> : <Calendar className="w-3 h-3" />}
                Voir l&apos;historique des cotes
            </button>
        );
    }

    return (
        <div className="mt-6 bg-slate-900/40 border border-slate-800 p-4 rounded-xl">
            <h4 className="text-[10px] font-black text-slate-500 uppercase tracking-[0.2em] mb-4 flex items-center gap-2">
                <TrendingDown className="w-3 h-3" /> FLUX DES MARCHÉS (OPEN VS NOW)
            </h4>
            
            <div className="space-y-4">
                <div className="grid grid-cols-5 gap-2 text-center border-b border-slate-800 pb-2 mb-2">
                    <div className="text-[8px] font-bold text-slate-600 uppercase">H</div>
                    <div className="text-[8px] font-bold text-slate-600 uppercase">D</div>
                    <div className="text-[8px] font-bold text-slate-600 uppercase">A</div>
                    <div className="text-[8px] font-bold text-slate-600 uppercase">O2.5</div>
                    <div className="text-[8px] font-bold text-slate-600 uppercase">U2.5</div>
                </div>

                {/* Opening Odds Row */}
                <div className="grid grid-cols-5 gap-2 text-center opacity-50">
                    <div className="text-[10px] font-mono font-bold text-white">@{history.opening.h?.toFixed(2) || '-'}</div>
                    <div className="text-[10px] font-mono font-bold text-white">@{history.opening.d?.toFixed(2) || '-'}</div>
                    <div className="text-[10px] font-mono font-bold text-white">@{history.opening.a?.toFixed(2) || '-'}</div>
                    <div className="text-[10px] font-mono font-bold text-white">@{history.opening.o25?.toFixed(2) || '-'}</div>
                    <div className="text-[10px] font-mono font-bold text-white">@{history.opening.u25?.toFixed(2) || '-'}</div>
                    <span className="col-span-12 text-[7px] font-bold text-slate-700 text-left uppercase pl-1 mt-1">Cotes d&apos;ouverture</span>
                </div>

                {/* Latest Odds Row with Move Indicator */}
                {history.history && history.history.length > 0 && (
                    <div className="grid grid-cols-5 gap-2 text-center pt-2 border-t border-slate-800/30">
                        {['h', 'd', 'a', 'o25', 'u25'].map((key) => {
                            const current = history.history[history.history.length - 1].odds[key];
                            const open = history.opening[key];
                            const diff = open && current ? (1/open < 1/current ? 1 : -1) : 0;
                            return (
                                <div key={key} className="flex flex-col items-center">
                                    <span className={`text-[11px] font-black ${diff > 0 ? 'text-emerald-400' : diff < 0 ? 'text-rose-400' : 'text-white'}`}>
                                        @{current?.toFixed(2) || '-'}
                                    </span>
                                    {diff !== 0 && (
                                        <div className={`text-[7px] font-bold uppercase mt-0.5 ${diff > 0 ? 'text-emerald-500' : 'text-rose-500'}`}>
                                            {diff > 0 ? 'DROP' : 'RISE'}
                                        </div>
                                    )}
                                </div>
                            );
                        })}
                        <span className="col-span-5 text-[7px] font-bold text-cyan-500 text-left uppercase pl-1 mt-1">Dernière cotation</span>
                    </div>
                )}
            </div>
            
            <button 
                onClick={() => setHistory(null)}
                className="mt-4 w-full py-1 text-[9px] font-bold text-slate-600 hover:text-slate-400 transition-colors uppercase tracking-widest"
            >
                Masquer l&apos;historique
            </button>
        </div>
    );
});
MarketHistoryTimeline.displayName = 'MarketHistoryTimeline';

export default memo(MatchDetail);
