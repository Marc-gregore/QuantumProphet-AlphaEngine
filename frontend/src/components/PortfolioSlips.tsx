import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Network, AlertCircle, RefreshCw, Trophy, CalendarRange } from 'lucide-react';
import { API_URL, fetchPortfolioWeek } from '@/lib/api';
import { readJsonSafe } from '@/lib/http';

interface ComboLeg {
    id: string | number;
    home: string;
    away: string;
    pick: string;
    prob: number;
    odds: number;
    ev: number;
    time: string;
    date_short?: string;
    league?: string;
}

interface PortfolioCombo {
    legs: ComboLeg[];
    combo_odds: number;
    combo_prob: number;
    combo_ev: number;
    suggested_stake: number;
    kelly_raw: number;
    edge_fill_fallback?: boolean;
    same_league_excess?: number;
    same_league_factor?: number | null;
    type?: string;
}

const WEEK_OPTIONS = [3, 5, 7, 10, 14] as const;

export default function PortfolioSlips() {
    const [portfolios, setPortfolios] = useState<PortfolioCombo[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    /** Court terme = endpoint historique /portfolio (J + J+1 UTC, inchangé). */
    const [windowMode, setWindowMode] = useState<'short' | 'week'>('short');
    const [weekDays, setWeekDays] = useState<number>(7);
    const [resolvedMeta, setResolvedMeta] = useState<{ lookahead_days?: number; kind?: string } | null>(null);
    const initialFetchDone = useRef(false);

    const fetchPortfolios = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            if (windowMode === 'week') {
                const data = await fetchPortfolioWeek(weekDays);
                setResolvedMeta({ lookahead_days: data.lookahead_days, kind: data.kind });
                setPortfolios(data.portfolios || []);
            } else {
                const url = `${API_URL}/portfolio`;
                const res = await fetch(url);
                const { json: data, rawText, status } = await readJsonSafe<{ error?: string; portfolios?: PortfolioCombo[] }>(res);
                if (data === null) {
                    throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
                }
                if (!res.ok) throw new Error(data.error || "Failed to communicate with the Portfolio Optimizer");
                if (data.error) throw new Error(data.error);
                setResolvedMeta(null);
                setPortfolios(data.portfolios || []);
            }
        } catch (err: unknown) {
            setError((err as Error).message || "Failed to load optimized portfolios");
        } finally {
            setLoading(false);
            initialFetchDone.current = true;
        }
    }, [windowMode, weekDays]);

    useEffect(() => {
        fetchPortfolios();
    }, [fetchPortfolios]);

    const showBootSpinner = loading && !initialFetchDone.current;

    if (showBootSpinner) {
        return (
            <div className="flex animate-pulse space-x-4 items-center justify-center p-8 bg-slate-900/50 rounded-2xl border border-slate-700">
                <RefreshCw className="w-6 h-6 animate-spin text-purple-400" />
                <span className="text-slate-300 font-medium">Génération des Combinés Intelligents...</span>
            </div>
        );
    }

    const emptyState = (
        <div className="p-8 bg-slate-900/50 border border-slate-700 rounded-2xl text-center">
            <Trophy className="w-12 h-12 text-slate-600 mx-auto mb-3" />
            <h3 className="text-xl font-bold text-slate-300 mb-2">Aucun Combiné Optimisé</h3>
            <p className="text-slate-500">
                {windowMode === 'week'
                    ? `Pas assez de value bets dans le cache pour la fenêtre ${resolvedMeta?.lookahead_days ?? weekDays} j. (seuil edge &gt; 2 %, comme les fiches).`
                    : "Pas assez de matchs éligibles (analyse + cotes 1X2 réelles, hors CRITICAL) avec edge &gt; 2 % sur la fenêtre courte."}
            </p>
        </div>
    );

    return (
        <div className="space-y-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between mb-2">
                <div>
                    <h2 className="text-2xl font-black text-white flex items-center gap-3 flex-wrap">
                        <Network className="w-7 h-7 text-purple-400" />
                        Portfolio Optimizer{" "}
                        <span className="text-xs font-bold px-2 py-1 bg-purple-500/20 text-purple-300 rounded-md">
                            Aligné fiches IA
                        </span>
                        {windowMode === 'week' && resolvedMeta?.lookahead_days != null && (
                            <span className="text-xs font-bold px-2 py-1 bg-teal-500/20 text-teal-200 rounded-md flex items-center gap-1">
                                <CalendarRange className="w-3.5 h-3.5" />
                                Fenêtre {resolvedMeta.lookahead_days} j.
                            </span>
                        )}
                    </h2>
                    <p className="text-sm text-slate-400 mt-1">
                        Combinés alignés sur la logique des fiches (Béton 48 h / Équilibre plafond cote / Jackpot toutes les values). Vue semaine = même moteur, fenêtre de dates élargie. Les % de mise (5 / 2,5 / 1 %) sont des repères de bankroll, pas un Kelly calculé sur le ticket.
                    </p>
                    {portfolios.some((p) => p.edge_fill_fallback) ? (
                        <p className="text-xs text-amber-200/90 mt-2 rounded-lg border border-amber-500/40 bg-amber-950/30 px-3 py-2">
                            <strong>Remplissage :</strong> au moins un ticket Équilibre / Jackpot utilise des sélections sans edge au-dessus du seuil (2&nbsp;%) — affichage des meilleurs edges disponibles, pas du value pur.
                        </p>
                    ) : null}
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                        <span className="text-xs text-slate-500 uppercase tracking-wide">Horizon</span>
                        <button
                            type="button"
                            onClick={() => setWindowMode('short')}
                            className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${windowMode === 'short'
                                ? 'bg-purple-600/40 border-purple-400 text-white'
                                : 'bg-slate-800/80 border-slate-600 text-slate-400 hover:text-white'
                                }`}
                        >
                            Court terme (J + J+1)
                        </button>
                        <button
                            type="button"
                            onClick={() => setWindowMode('week')}
                            className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition-all ${windowMode === 'week'
                                ? 'bg-teal-600/30 border-teal-400/80 text-teal-100'
                                : 'bg-slate-800/80 border-slate-600 text-slate-400 hover:text-white'
                                }`}
                        >
                            Fenêtre glissante
                        </button>
                        {windowMode === 'week' && (
                            <select
                                value={weekDays}
                                onChange={(e) => setWeekDays(Number(e.target.value))}
                                className="bg-slate-900 border border-slate-600 rounded-lg px-2 py-1.5 text-xs font-semibold text-slate-200"
                                aria-label="Nombre de jours"
                            >
                                {WEEK_OPTIONS.map((n) => (
                                    <option key={n} value={n}>{n} jours</option>
                                ))}
                            </select>
                        )}
                    </div>
                </div>
                <button onClick={fetchPortfolios} disabled={loading} className="p-2 hover:bg-slate-800 rounded-full transition-colors text-slate-400 hover:text-white self-end sm:self-start disabled:opacity-50">
                    <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
                </button>
            </div>

            {error ? (
                <div className="p-6 bg-red-900/20 border border-red-500/30 rounded-2xl flex items-center gap-4">
                    <AlertCircle className="w-6 h-6 text-red-400 shrink-0" />
                    <p className="text-red-200">{error}</p>
                </div>
            ) : null}

            {loading && initialFetchDone.current ? (
                <div className="flex items-center gap-2 text-sm text-slate-400 px-1">
                    <RefreshCw className="w-4 h-4 animate-spin text-purple-400" />
                    Mise à jour des tickets…
                </div>
            ) : null}

            {!loading && !error && portfolios.length === 0 ? emptyState : null}

            {portfolios.length > 0 && !error ? (
            <div className={`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 ${loading && initialFetchDone.current ? 'opacity-60 pointer-events-none' : ''}`}>
                {portfolios.map((p, idx) => (
                    <div key={idx} className={`bg-slate-800/80 border rounded-2xl overflow-hidden shadow-xl transition-all group ${p.type?.includes("ALPHA") ? 'border-fuchsia-500/50 hover:border-fuchsia-400 bg-gradient-to-br from-slate-800/80 to-fuchsia-900/10' : 'border-slate-700/50 hover:border-purple-500/30'}`}>
                        {/* Header */}
                        <div className="p-4 border-b border-slate-700 bg-slate-900/40 flex justify-between items-center">
                            <div className="flex items-center gap-2">
                                <span className={`px-2.5 py-1 font-bold text-xs rounded-md ${p.type?.includes("ALPHA") ? 'bg-fuchsia-600 text-white shadow-[0_0_10px_rgba(192,38,211,0.5)]' : 'bg-slate-800 text-slate-300'}`}>
                                    {p.type?.includes("ALPHA") ? 'SYNDICATE FAVORITE' : `TICKET #${idx + 1}`}
                                </span>
                                {p.type?.includes("ALPHA") && (
                                    <span className="px-2 py-0.5 bg-fuchsia-500/20 text-fuchsia-300 text-[10px] font-black uppercase tracking-wider rounded border border-fuchsia-500/30">
                                        Alpha High-Conviction
                                    </span>
                                )}
                                <span className="text-xs font-semibold text-slate-500">{p.legs.length} Sélections</span>
                            </div>
                            <div className="text-right">
                                <div className="text-green-400 font-bold text-sm">+{p.combo_ev}% EV</div>
                                {(p.same_league_excess ?? 0) > 0 && (
                                    <div className="text-[10px] text-amber-400/90 font-semibold mt-0.5 max-w-[140px] ml-auto leading-tight">
                                        Corrélation ligue : ×{p.same_league_factor?.toFixed(3) ?? "?"} sur P(combiné)
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Legs */}
                        <div className="p-4 space-y-3">
                            {p.legs.map((leg, legIdx) => (
                                <div key={legIdx} className="flex justify-between items-center text-sm">
                                    <div className="flex flex-col">
                                        <span className="text-slate-300 font-medium truncate max-w-[150px]">{leg.home}</span>
                                        <span className="text-slate-500 truncate max-w-[150px]">{leg.away}</span>
                                    </div>
                                    <div className="flex flex-col items-end">
                      <span className="text-white font-bold px-2.5 py-1 bg-slate-700/50 rounded-md border border-slate-600 mb-1">
                                            {leg.pick}
                                        </span>
                                        <span className="text-xs text-slate-400 text-right">
                                            {leg.date_short ? <span className="text-teal-400/90 mr-1.5">{leg.date_short}</span> : null}
                                            {leg.time ? `${leg.time} · ` : ''}
                                            {leg.league ? <span className="text-slate-500 mr-1 truncate max-w-[72px] inline-block align-bottom" title={leg.league}>{leg.league.split(" - ").pop()?.slice(0, 18)}</span> : null}
                                            @ {leg.odds.toFixed(2)}
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Footer / Summary */}
                        <div className="p-4 pt-3 bg-purple-900/10 border-t border-purple-500/20">
                            <div className="flex justify-between items-end">
                                <div>
                                    <p className="text-xs text-slate-400 mb-0.5">Mise Conseillée</p>
                                    <p className="text-lg font-black text-white">{p.suggested_stake}% <span className="text-xs font-normal text-slate-400">Bankroll</span></p>
                                </div>
                                <div className="text-right">
                                    <p className="text-xs text-slate-400 mb-0.5">Cote Totale</p>
                                    <p className="text-lg font-black text-purple-300">@ {p.combo_odds.toFixed(2)}</p>
                                </div>
                            </div>
                        </div>
                    </div>
                ))}
            </div>
            ) : null}
        </div>
    );
}
