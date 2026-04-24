"use client";

import React, { useState, useEffect } from "react";
import { Zap, AlertTriangle, TrendingUp, CheckCircle2, RotateCw } from "lucide-react";
import { API_URL } from "@/lib/api";
import { readJsonSafe } from "@/lib/http";

type Surebet = {
  match: string;
  id: string;
  type: string;
  profit_pct: number;
  margin: number;
  outcomes: {
    home: { odds: number; bookmaker: string; stake: number };
    draw: { odds: number; bookmaker: string; stake: number };
    away: { odds: number; bookmaker: string; stake: number };
  };
};

type Middle = {
  match: string;
  id: string;
  type: string;
  profit_pct: number;
  risk?: number;
  outcomes: {
    over: { line: number; odds: number; bookmaker: string; stake?: number };
    under: { line: number; odds: number; bookmaker: string; stake?: number };
  };
};

export default function SurebetsDashboard() {
  const [data, setData] = useState<{ surebets: Surebet[]; middles: Middle[]; scanned_matches?: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSurebets = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/surebets?sport=soccer_epl`);
      const { json, rawText, status } = await readJsonSafe<{
        error?: string;
        surebets?: Surebet[];
        middles?: Middle[];
        scanned_matches?: number;
      }>(res);
      if (json === null) {
        throw new Error(
          `Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`,
        );
      }
      if (!res.ok) throw new Error(json.error || "Failed to fetch surebets from the API");
      if (json.error) throw new Error(json.error);
      setData({ surebets: json.surebets || [], middles: json.middles || [], scanned_matches: json.scanned_matches });
    } catch (err: any) {
      console.error(err);
      setError(err.message || "An unexpected error occurred.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSurebets();
  }, []);

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500 max-w-7xl mx-auto">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
            <Zap className="h-8 w-8 text-yellow-400" /> Scanner d'Arbitrage (Surebets)
          </h2>
          <p className="text-slate-400 mt-2 font-medium">
            Détection en temps réel d'opportunités de paris sans risque inter-bookmakers. (Mise totale simulée : 100 unités)
          </p>
        </div>
        <button
          onClick={fetchSurebets}
          disabled={loading}
          className={`flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-bold shadow-lg transition-all border ${
            loading
              ? 'bg-slate-800 border-slate-700 text-slate-500 cursor-not-allowed'
              : 'bg-yellow-500 text-slate-900 border-yellow-400 hover:bg-yellow-400 hover:shadow-[0_0_20px_rgba(250,204,21,0.5)]'
          }`}
        >
          <RotateCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          {loading ? 'Scan en cours...' : 'Relancer le Scan'}
        </button>
      </div>

      {error ? (
        <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-6 text-center shadow-lg shadow-red-900/10 flex flex-col items-center gap-3">
          <AlertTriangle className="h-10 w-10 text-red-400" />
          <p className="text-red-300 font-medium">{error}</p>
          <button onClick={fetchSurebets} className="mt-2 text-sm text-red-400 underline hover:text-red-300">Réessayer</button>
        </div>
      ) : loading && !data ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="animate-pulse bg-slate-800/60 rounded-2xl h-64 border border-slate-700"></div>
          ))}
        </div>
      ) : data ? (
        <>
          {data.scanned_matches !== undefined && (
            <div className="bg-slate-800/50 border border-slate-700 rounded-lg py-2 px-4 inline-flex items-center gap-2">
              <span className="text-slate-400 text-sm">Marchés scannés:</span>
              <span className="text-white font-bold">{data.scanned_matches}</span>
            </div>
          )}

          {data.surebets.length === 0 && data.middles.length === 0 ? (
             <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-16 text-center flex flex-col items-center">
               <CheckCircle2 className="h-16 w-16 text-slate-600 mb-4" />
               <h3 className="text-xl font-bold text-slate-300">Aucune faille détectée</h3>
               <p className="text-slate-500 mt-2 max-w-md">
                 Le marché est parfaitement calibré en ce moment. Revenez plus tard ou lancez un nouveau scan avant les matchs.
               </p>
             </div>
          ) : (
            <div className="space-y-12">
              {/* SUREBETS */}
              {data.surebets.length > 0 && (
                <div className="space-y-6">
                  <h3 className="text-xl font-bold text-emerald-400 flex items-center gap-2 border-b border-slate-800 pb-3">
                    <TrendingUp className="h-5 w-5" /> Faille 1X2 - Profit Garanti
                  </h3>
                  <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                    {data.surebets.map((sb, idx) => (
                      <div key={idx} className="bg-gradient-to-br from-emerald-950/40 to-slate-900/60 border border-emerald-500/30 rounded-2xl p-6 shadow-xl relative overflow-hidden group hover:border-emerald-500/60 transition-colors">
                        <div className="absolute top-0 right-0 bg-emerald-500 text-emerald-950 text-xs font-black px-4 py-1.5 rounded-bl-xl shadow-lg">
                          +{sb.profit_pct}% PROFIT NET
                        </div>
                        <h4 className="font-bold text-lg mb-4 text-white">{sb.match}</h4>

                        <div className="grid grid-cols-3 gap-3">
                           {/* HOME */}
                           <div className="bg-slate-900 rounded-xl p-3 border border-slate-700 flex flex-col relative overflow-hidden">
                             <span className="text-xs text-slate-400 font-bold mb-1">Domicile (1)</span>
                             <span className="text-xl font-black text-white">{sb.outcomes.home.odds.toFixed(2)}</span>
                             <span className="text-xs text-indigo-400 font-medium truncate mt-1">{sb.outcomes.home.bookmaker}</span>
                             
                             <div className="mt-3 pt-3 border-t border-slate-800">
                               <span className="text-xs text-slate-500 block">Mise requise:</span>
                               <span className="text-sm font-bold text-emerald-400">{sb.outcomes.home.stake} U</span>
                             </div>
                           </div>
                           
                           {/* DRAW */}
                           <div className="bg-slate-900 rounded-xl p-3 border border-slate-700 flex flex-col relative overflow-hidden">
                             <span className="text-xs text-slate-400 font-bold mb-1">Nul (X)</span>
                             <span className="text-xl font-black text-white">{sb.outcomes.draw.odds.toFixed(2)}</span>
                             <span className="text-xs text-indigo-400 font-medium truncate mt-1">{sb.outcomes.draw.bookmaker}</span>
                             
                             <div className="mt-3 pt-3 border-t border-slate-800">
                               <span className="text-xs text-slate-500 block">Mise requise:</span>
                               <span className="text-sm font-bold text-emerald-400">{sb.outcomes.draw.stake} U</span>
                             </div>
                           </div>

                           {/* AWAY */}
                           <div className="bg-slate-900 rounded-xl p-3 border border-slate-700 flex flex-col relative overflow-hidden">
                             <span className="text-xs text-slate-400 font-bold mb-1">Extérieur (2)</span>
                             <span className="text-xl font-black text-white">{sb.outcomes.away.odds.toFixed(2)}</span>
                             <span className="text-xs text-indigo-400 font-medium truncate mt-1">{sb.outcomes.away.bookmaker}</span>
                             
                             <div className="mt-3 pt-3 border-t border-slate-800">
                               <span className="text-xs text-slate-500 block">Mise requise:</span>
                               <span className="text-sm font-bold text-emerald-400">{sb.outcomes.away.stake} U</span>
                             </div>
                           </div>
                        </div>

                        <div className="mt-5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl p-3 flex justify-between items-center">
                          <span className="text-sm font-medium text-emerald-100">Retour total sur 100 U:</span>
                          <span className="text-lg font-black text-emerald-400">{(100 + sb.profit_pct).toFixed(2)} U</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* MIDDLES */}
              {data.middles.length > 0 && (
                <div className="space-y-6">
                  <h3 className="text-xl font-bold text-purple-400 flex items-center gap-2 border-b border-slate-800 pb-3">
                    <TrendingUp className="h-5 w-5" /> Asian Middles - Gain asymétrique
                  </h3>
                  <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                    {data.middles.map((md, idx) => (
                      <div key={idx} className="bg-gradient-to-br from-purple-950/40 to-slate-900/60 border border-purple-500/30 rounded-2xl p-6 shadow-xl relative overflow-hidden group hover:border-purple-500/60 transition-colors">
                        <div className="absolute top-0 right-0 bg-purple-500 text-purple-950 text-xs font-black px-4 py-1.5 rounded-bl-xl shadow-lg">
                          +{md.profit_pct}% EN CAS DE MIDDLE
                        </div>
                        <h4 className="font-bold text-lg mb-1 text-white">{md.match}</h4>
                        <p className="text-xs text-slate-400 mb-4">{md.type}</p>

                        <div className="grid grid-cols-2 gap-4">
                           {/* OVER */}
                           <div className="bg-slate-900 rounded-xl p-4 border border-slate-700 flex flex-col justify-between">
                             <div>
                               <span className="text-xs text-slate-400 font-bold block mb-1">Over {md.outcomes.over.line}</span>
                               <span className="text-2xl font-black text-white">{md.outcomes.over.odds.toFixed(2)}</span>
                               <span className="text-xs text-indigo-400 font-medium truncate block mt-1">{md.outcomes.over.bookmaker}</span>
                             </div>
                             {md.outcomes.over.stake && (
                               <div className="mt-4 pt-4 border-t border-slate-800">
                                 <span className="text-xs text-slate-500 block">Mise suggérée:</span>
                                 <span className="text-sm font-bold text-purple-400">{md.outcomes.over.stake} U</span>
                               </div>
                             )}
                           </div>
                           
                           {/* UNDER */}
                           <div className="bg-slate-900 rounded-xl p-4 border border-slate-700 flex flex-col justify-between">
                             <div>
                               <span className="text-xs text-slate-400 font-bold block mb-1">Under {md.outcomes.under.line}</span>
                               <span className="text-2xl font-black text-white">{md.outcomes.under.odds.toFixed(2)}</span>
                               <span className="text-xs text-indigo-400 font-medium truncate block mt-1">{md.outcomes.under.bookmaker}</span>
                             </div>
                             {md.outcomes.under.stake && (
                               <div className="mt-4 pt-4 border-t border-slate-800">
                                 <span className="text-xs text-slate-500 block">Mise suggérée:</span>
                                 <span className="text-sm font-bold text-purple-400">{md.outcomes.under.stake} U</span>
                               </div>
                             )}
                           </div>
                        </div>
                        
                        {md.risk !== undefined && (
                          <div className={`mt-5 border rounded-xl p-3 flex justify-between items-center ${md.risk > 0 ? 'bg-red-500/10 border-red-500/20' : 'bg-emerald-500/10 border-emerald-500/20'}`}>
                            <span className="text-sm font-medium text-slate-300">Coût / Perte max si raté:</span>
                            <span className={`text-sm font-bold ${md.risk > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                              {md.risk > 0 ? `-${md.risk}%` : 'Aucun risque (Arbitrage pur)'}
                            </span>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
