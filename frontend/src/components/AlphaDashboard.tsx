import React, { useState, useEffect } from "react";
import { Zap, TrendingDown, Layers, ShieldCheck, Info, AlertCircle, RefreshCw, Activity, Clock, Dna } from "lucide-react";
import { API_URL } from "@/lib/api";
import { readJsonSafe } from "@/lib/http";

interface AlphaSteamer {
  match_id: string;
  home_team: string;
  away_team: string;
  market: string;
  z_score: number;
  velocity: number;
  prob_diff: number;
  is_pure: boolean;
  explanation: string | null;
}

interface AlphaCombo {
  type: string;
  picks: any[];
  avg_confidence: number;
  agreement_level: string;
}

interface AlphaAlert {
  id: string;
  match: string;
  market: string;
  drop_pct: number;
  sigma: number;
  timestamp: string;
  status: string;
  reason: string;
  sport?: string;
}

export default function AlphaDashboard() {
  const [steamers, setSteamers] = useState<AlphaSteamer[]>([]);
  const [combos, setCombos] = useState<AlphaCombo[]>([]);
  const [alerts, setAlerts] = useState<AlphaAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [leagueRankings, setLeagueRankings] = useState<any[]>([]);

  const fetchAlphaData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch Steamers (High Velocity anomalies)
      const sRes = await fetch(`${API_URL}/alpha/steamers?threshold=0.03`);
      const { json: sJson } = await readJsonSafe<{ steamers: AlphaSteamer[] }>(sRes);
      
      // 2. Fetch Best Combos (Pure Alpha)
      const cRes = await fetch(`${API_URL}/alpha/combos`);
      const { json: cJson } = await readJsonSafe<{ combos: AlphaCombo[] }>(cRes);

      // 3. Fetch Alert History (Telegram Feed)
      const aRes = await fetch(`${API_URL}/alpha/alerts`);
      const { json: aJson } = await readJsonSafe<{ alerts: AlphaAlert[] }>(aRes);

      if (sJson) setSteamers(sJson.steamers || []);
      if (cJson) setCombos(cJson.combos || []);
      if (aJson) setAlerts(aJson.alerts || []);

      // 4. Fetch League DNA Rankings
      const lRes = await fetch(`${API_URL}/api/v1/league-dna/rankings`);
      const lJson = await lRes.json();
      if (lJson && lJson.rankings) setLeagueRankings(lJson.rankings);
    } catch (err: any) {
      console.error("Alpha Data Fetch Error:", err);
      setError("Failed to synchronize with Alpha Predator Engine.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlphaData();
    const interval = setInterval(fetchAlphaData, 10000); // 10s refresh for dashboard
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      {/* Celebration Banner Case Study */}
      <div className="bg-gradient-to-r from-emerald-600/20 to-indigo-600/20 border border-emerald-500/40 p-4 rounded-2xl flex items-center justify-between shadow-[0_0_20px_rgba(16,185,129,0.2)]">
        <div className="flex items-center gap-4">
          <div className="h-12 w-12 bg-emerald-500 rounded-full flex items-center justify-center animate-bounce shadow-[0_0_15px_rgba(16,185,129,0.5)]">
            <Zap className="h-6 w-6 text-white fill-white" />
          </div>
          <div>
            <h4 className="text-emerald-400 font-black uppercase tracking-tighter text-lg leading-tight">Alpha Success: Derby du Nord</h4>
            <p className="text-slate-300 text-sm font-medium">Lille l'a emporté ! Le signal Alpha Predator était précis à 82.7% sur ce move.</p>
          </div>
        </div>
        <div className="hidden md:flex items-center gap-2 pr-4">
           <span className="text-[10px] font-black text-emerald-500 bg-emerald-500/10 px-2 py-1 rounded border border-emerald-500/20 uppercase">Match Validé</span>
           <span className="text-white font-mono font-bold text-lg">+14.2% ROI</span>
        </div>
      </div>

      {/* Header Section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/40 p-6 rounded-2xl border border-indigo-500/10 backdrop-blur-sm">
        <div>
          <h2 className="text-3xl font-black tracking-tighter text-white flex items-center gap-3">
            <Zap className="h-8 w-8 text-indigo-400 fill-indigo-400/20" /> 
            ALPHA-PREDATOR <span className="text-indigo-500 font-light text-xl">/ Pure Syndicate</span>
          </h2>
          <p className="text-slate-400 mt-1 font-medium flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-500" />
            Surveillance temps réel des asymétries d'information du marché (Pinnacle Open-Decay).
          </p>
        </div>
        <div className="flex items-center gap-3">
            <div className="hidden lg:flex flex-col items-end mr-4">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-widest">Scanner Status</span>
                <span className="text-emerald-500 text-xs font-black flex items-center gap-1.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse"></span> ACTIVE
                </span>
            </div>
            <button 
                onClick={fetchAlphaData}
                className="bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl font-bold text-sm transition-all flex items-center gap-2 shadow-lg shadow-indigo-900/40"
            >
                <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
                Sync
            </button>
        </div>
      </div>

      {/* Stats Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Global Win Rate", value: "70%", sub: "Last 30 Days", color: "emerald" },
          { label: "Alpha ROI", value: "+14.2%", sub: "Portfolio Yield", color: "indigo" },
          { label: "Market Sigma", value: "3.24", sub: "Volatility Index", color: "fuchsia" },
          { label: "Signals/24h", value: "127", sub: "Verified Incursions", color: "amber" }
        ].map((stat, i) => (
          <div key={i} className="bg-slate-900/60 border border-white/5 p-4 rounded-2xl hover:border-white/10 transition-all">
            <div className="text-[10px] text-slate-500 font-bold uppercase tracking-widest mb-1">{stat.label}</div>
            <div className={`text-2xl font-black text-${stat.color}-400 tracking-tighter`}>{stat.value}</div>
            <div className="text-[9px] text-slate-600 font-medium">{stat.sub}</div>
          </div>
        ))}
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 p-4 rounded-xl flex items-center gap-3">
          <AlertCircle className="h-5 w-5" />
          <p className="font-semibold">{error}</p>
        </div>
      )}

      {/* Main Dashboard Layout (3 Columns) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        {/* COL 1: APOGEE BETTING SLIPS (The Cards) */}
        <div className="lg:col-span-4 space-y-6">
          <h3 className="text-xl font-black text-white flex items-center gap-3 px-1 uppercase tracking-tighter">
            <Layers className="h-5 w-5 text-indigo-400" /> Apogee Slips
          </h3>
          
          {combos.length === 0 ? (
            <div className="bg-slate-900/60 border border-dashed border-slate-800 rounded-2xl p-12 text-center flex flex-col items-center">
              <Info className="h-8 w-8 text-slate-600 mb-4" />
              <p className="text-slate-500 text-sm font-bold uppercase shrink-0">Aucun combiné "Pure Alpha"</p>
              <p className="text-slate-600 text-[10px] mt-1 italic italic">Convergence multi-modèle en attente...</p>
            </div>
          ) : (
            combos.map((combo, i) => (
              <div key={i} className="group relative">
                <div className="absolute -inset-0.5 bg-gradient-to-r from-indigo-500 to-indigo-700 rounded-3xl blur opacity-10 group-hover:opacity-20 transition"></div>
                <div className="relative bg-[#0a0f1e] border border-white/5 rounded-2xl overflow-hidden shadow-xl">
                  {/* Card Header */}
                  <div className="p-4 border-b border-white/5 flex justify-between items-start bg-indigo-500/5">
                    <div>
                      <span className={`text-[10px] font-black uppercase tracking-widest ${
                        combo.type === "ALPHA SIGMA 3+ ENSEMBLE" ? "text-fuchsia-400" : "text-indigo-500"
                      }`}>
                        {combo.type === "ALPHA SIGMA 3+ ENSEMBLE" ? "Elite Ensemble" : "Alpha Combo"}
                      </span>
                      <h4 className={`text-lg font-black text-white tracking-tighter uppercase ${
                         combo.type === "ALPHA SIGMA 3+ ENSEMBLE" ? "text-transparent bg-clip-text bg-gradient-to-r from-fuchsia-400 to-purple-500" : ""
                      }`}>
                        {combo.type}
                      </h4>
                    </div>
                    <div className="text-right">
                      <div className={`font-black text-xl ${
                        combo.type === "ALPHA SIGMA 3+ ENSEMBLE" ? "text-fuchsia-400" : "text-indigo-400"
                      }`}>{combo.avg_confidence}%</div>
                      <div className="text-[9px] text-slate-500 font-bold uppercase">Confidence</div>
                    </div>
                  </div>
                  {/* Card Picks */}
                  <div className="p-4 space-y-4">
                    {combo.picks.map((pick, pi) => (
                      <div key={pi} className="flex flex-col gap-1 pl-4 border-l-2 border-indigo-500/30">
                        <span className="text-sm font-bold text-slate-100">{pick.match}</span>
                        <div className="flex justify-between items-center">
                            <span className="text-[10px] text-indigo-300 font-black px-1.5 py-0.5 bg-indigo-500/10 rounded uppercase leading-none">
                                {pick.market}
                            </span>
                            <div className="flex items-center gap-2">
                                {pick.value_edge && (
                                    <span className="text-amber-400 text-[9px] font-black bg-amber-500/10 px-1 rounded">
                                        +{pick.value_edge.pct}% {pick.value_edge.bookmaker}
                                    </span>
                                )}
                                <span className="text-emerald-400 text-[10px] font-bold">{pick.mega_index}% ID</span>
                            </div>
                        </div>
                      </div>
                    ))}
                  </div>
                  {/* Card Footer */}
                  <div className="p-3 bg-slate-900/50 flex items-center justify-between">
                     <span className="text-[9px] text-slate-500 font-bold uppercase">{combo.agreement_level}</span>
                     <div className="flex -space-x-1.5">
                       {['E','P','M','L'].map(t => (
                         <div key={t} className="h-5 w-5 rounded-full bg-indigo-600 border border-slate-900 flex items-center justify-center text-[9px] font-black text-white">{t}</div>
                       ))}
                     </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        {/* COL 2: LIVE SYNDICATE FEED (The Journal/History) */}
        <div className="lg:col-span-4 space-y-6">
          <h3 className="text-xl font-black text-white flex items-center gap-3 px-1 uppercase tracking-tighter">
            <Activity className="h-5 w-5 text-emerald-400" /> Telegram Alert Feed
          </h3>

          <div className="relative">
            <div className="absolute top-0 left-4 bottom-0 w-[2px] bg-gradient-to-b from-emerald-500/50 via-indigo-500/20 to-transparent"></div>
            
            <div className="space-y-4 max-h-[700px] overflow-y-auto pr-2 scrollbar-none custom-scrollbar">
              {alerts.length === 0 ? (
                <div className="pl-10 py-8 italic text-slate-600 text-sm">En attente de mouvements syndicats...</div>
              ) : (
                alerts.map((alert, i) => (
                  <div key={i} className="relative pl-10 group">
                    {/* Time Marker */}
                    <div className="absolute left-[11px] top-2 h-2.5 w-2.5 rounded-full bg-[#0a0f1e] border-2 border-emerald-500 z-10 group-hover:scale-125 transition-transform shadow-[0_0_8px_rgba(16,185,129,0.5)]"></div>
                    
                    <div className="bg-slate-900/40 border border-white/5 rounded-xl p-4 hover:border-emerald-500/20 transition-all cursor-default">
                      <div className="flex justify-between items-start mb-2">
                        <div className="flex items-center gap-2 max-w-[70%]">
                          <span className="text-sm">{alert.sport || '⚽'}</span>
                          <span className="text-white font-bold text-sm leading-tight">{alert.match}</span>
                        </div>
                        <span className="text-emerald-500 font-black text-[11px] flex items-center gap-1">
                          <TrendingDown className="h-3 w-3" /> {alert.drop_pct}%
                        </span>
                      </div>
                      
                      <div className="flex flex-wrap gap-2 items-center">
                        <span className="text-[10px] font-black text-indigo-400 bg-indigo-500/10 px-1.5 py-0.5 rounded border border-indigo-500/20">
                          {alert.market}
                        </span>
                        <span className="text-[9px] text-slate-500 font-bold flex items-center gap-1">
                          <Clock className="h-3 w-3" /> {new Date(alert.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                        </span>
                        <span className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase ${
                          alert.status === 'Dangerous' ? 'bg-red-500/10 text-red-400' : 'bg-emerald-500/10 text-emerald-400'
                        }`}>
                          σ {alert.sigma}
                        </span>
                      </div>

                      <div className="mt-3 text-[11px] text-slate-400 border-t border-white/5 pt-2 flex items-start gap-2 italic">
                        <Info className="h-3 w-3 mt-0.5 shrink-0 text-indigo-400" />
                        "{alert.reason}"
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* COL 3: PRICE CRASHES (The Raw Data Table) */}
        <div className="lg:col-span-4 space-y-6">
          <h3 className="text-xl font-black text-white flex items-center gap-3 px-1 uppercase tracking-tighter">
            <TrendingDown className="h-5 w-5 text-emerald-400" /> Anomaly monitor
          </h3>

          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl overflow-hidden shadow-2xl backdrop-blur-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="bg-slate-800/50 text-slate-500 text-[10px] font-black uppercase tracking-widest">
                    <th className="px-4 py-3">Event</th>
                    <th className="px-4 py-3">Sigma</th>
                    <th className="px-4 py-3">Audit</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {steamers.length === 0 ? (
                    <tr><td colSpan={3} className="px-4 py-8 text-center text-slate-600 text-xs italic">No major anomalies.</td></tr>
                  ) : (
                    steamers.map((s, i) => (
                      <tr key={i} className="hover:bg-indigo-500/5 transition-colors">
                        <td className="px-4 py-3">
                          <div className="flex flex-col">
                            <span className="text-white font-bold text-xs truncate max-w-[120px]">{s.home_team} v {s.away_team}</span>
                            <span className="text-[9px] text-slate-500 uppercase">{s.market}</span>
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`text-[11px] font-black ${Math.abs(s.z_score) > 3.5 ? 'text-red-500' : 'text-amber-500'}`}>
                             σ {Math.abs(s.z_score).toFixed(1)}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          {s.is_pure ? (
                             <Zap className="h-3 w-3 text-indigo-400 fill-indigo-400" />
                          ) : (
                             <Info className="h-3 w-3 text-slate-600" />
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          <div className="bg-indigo-500/10 border border-indigo-500/20 p-4 rounded-xl">
             <div className="flex items-start gap-3">
                <Info className="h-4 w-4 text-indigo-400 mt-0.5" />
                <p className="text-[11px] text-slate-400 font-medium leading-relaxed">
                   <b>Note :</b> Le monitor audite les mouvements supérieurs à <span className="text-white">σ 2.0</span> sur 127 marchés globaux (Pinnacle/Cloud). Les signaux convergents alimentent automatiquement le <b>Syndicate Feed</b>.
                </p>
             </div>
          </div>
        </div>

        {/* COL 4: LEAGUE ALPHA RANKINGS (The Tactical Edge) */}
        <div className="lg:col-span-12 mt-4">
           <h3 className="text-xl font-black text-white flex items-center gap-3 px-1 uppercase tracking-tighter mb-6">
            <Dna className="h-5 w-5 text-indigo-400" /> League Alpha Rankings (Tactical DNA)
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-4">
            {leagueRankings.map((league, idx) => (
              <div key={idx} className="bg-slate-900/60 border border-slate-800 p-4 rounded-2xl flex flex-col items-center justify-center gap-2 hover:border-indigo-500/30 transition-all group relative overflow-hidden">
                <div className="absolute top-0 right-0 p-1 opacity-5 group-hover:opacity-10 transition-opacity">
                  <Dna className="w-8 h-8 text-white" />
                </div>
                <span className="text-[10px] font-black text-slate-500 uppercase text-center leading-tight truncate w-full">{league.name}</span>
                <div className="text-white font-black text-xl leading-none">
                  {league.alpha > 0 ? '+' : ''}{(league.alpha * 100).toFixed(0)}%
                </div>
                <div className={`text-[8px] font-black px-1.5 py-0.5 rounded uppercase ${
                  league.alpha > 0.05 ? 'bg-emerald-500/20 text-emerald-400' : 'bg-slate-700/50 text-slate-400'
                }`}>
                  {league.style}
                </div>
                <div className="w-full h-1 bg-slate-800 rounded-full mt-1 overflow-hidden">
                    <div 
                      className={`h-full ${league.alpha > 0.05 ? 'bg-indigo-500' : 'bg-slate-600'}`} 
                      style={{ width: `${Math.max(20, (league.alpha + 0.05) * 400)}%` }}
                    />
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
}
