"use client";

import React, { useState, useEffect, useMemo, useCallback, useRef } from "react";
import { Zap, Search, RefreshCw, ChevronDown } from "lucide-react";
import MatchTable from "@/components/MatchTable";
import MatchDetail from "@/components/MatchDetail";
import StatsBar from "@/components/StatsBar";
import ProgressBar from "@/components/ProgressBar";
import AutocompleteSearch from "@/components/AutocompleteSearch";
import { MatchData } from "@/lib/betting";

type LiveProbs = NonNullable<NonNullable<MatchData["liveStatus"]>["live_probs"]>;
import AISlipsPanel from "@/components/AISlipsPanel";
import { generateSlips } from "@/lib/slipGenerator";
import ResultsDashboard from "@/components/ResultsDashboard";
import PortfolioSlips from "@/components/PortfolioSlips";
import { API_URL } from "@/lib/api";
import { readJsonSafe } from "@/lib/http";



import BacktestDashboard from "@/components/BacktestDashboard";
import SurebetsDashboard from "@/components/SurebetsDashboard";
import PerformanceTab from "@/components/PerformanceTab";
import AlphaDashboard from "@/components/AlphaDashboard";
import AIChatPanel from "@/components/AIChatPanel";

export default function Home() {
  const [matches, setMatches] = useState<MatchData[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const detailsRef = useRef<HTMLDivElement>(null);

  // Progress state
  const [progress, setProgress] = useState({ total: 0, analyzed: 0, status_text: "" });
  const [search, setSearch] = useState("");
  const [valueThreshold, setValueThreshold] = useState(0.02);
  const [activeTab, setActiveTab] = useState<"upcoming" | "portfolios" | "results" | "backtest" | "surebets" | "performance" | "alpha">("upcoming");
  const [selectedLeague, setSelectedLeague] = useState<string>("All");
  const [demoMode, setDemoMode] = useState(false);




  const fetchMatches = useCallback(async (showLoading = true) => {
    try {
      const response = await fetch(`${API_URL}/matches`);
      const { json, rawText, status } = await readJsonSafe<{
        matches?: MatchData[];
        progress?: { total: number; analyzed: number; status_text: string };
        status?: string;
        demo_mode?: boolean;
      }>(response);
      if (json === null) {
        console.error(
          `API /matches (${status}) — réponse non-JSON:`,
          rawText.slice(0, 400),
        );
        setTimeout(() => fetchMatches(showLoading), 5000);
        return;
      }
      const data = json;

      const prog = data.progress || { total: 0, analyzed: 0, status_text: "" };
      setProgress(prog);
      if (typeof data.demo_mode === "boolean") setDemoMode(data.demo_mode);
      
      // CRITICAL FIX: Always update matches, even if still loading
      if (data.matches && data.matches.length > 0) {
        setMatches(data.matches);
      }

      // SMART POLLING: Keep polling every 2s if backend is still fetching or analyzing
      const isAnalyzing = prog.total > 0 && prog.analyzed < prog.total;
      if (data.status === "loading" || isAnalyzing) {
        setTimeout(() => fetchMatches(false), 2000);
      }

      // Only show global loading spinner if we have NO matches yet
      if (data.status === "loading" && (!data.matches || data.matches.length === 0)) {
        if (showLoading) setLoading(true);
      } else {
        setLoading(false);
      }
    } catch (err) {
      console.error(`API Error fetching matches from ${API_URL}/matches:`, err);
      setTimeout(() => fetchMatches(showLoading), 5000);
    }
  }, []);

  useEffect(() => {
    fetchMatches();
  }, [fetchMatches]);

  // Silent auto-refresh every 3 minutes (180000ms) to ensure odds sync
  useEffect(() => {
    const interval = setInterval(async () => {
      if (loading) return;
      try {
        await fetch(`${API_URL}/refresh`, { method: "POST" });
        setTimeout(() => fetchMatches(false), 3000);
      } catch (err) {
        console.error("Live Odds Auto-sync failed:", err);
      }
    }, 180000);
    return () => clearInterval(interval);
  }, [loading, fetchMatches]);

  // Live : scores + probas time-decay (backend) — polling plus fréquent (défaut 30 s, NEXT_PUBLIC_LIVE_POLL_MS)
  useEffect(() => {
    const pollMs = Math.max(
      15000,
      Math.min(120000, Number(process.env.NEXT_PUBLIC_LIVE_POLL_MS) || 30000),
    );
    const fetchLiveScores = async () => {
      try {
        const res = await fetch(`${API_URL}/live`);
        const { json: data } = await readJsonSafe<{
          live_matches?: Array<{
            id: number;
            home_score: number;
            away_score: number;
            status: string;
            elapsed: number;
            home_team?: string;
            away_team?: string;
            live_probs?: LiveProbs;
          }>;
        }>(res);
        if (data?.live_matches && Array.isArray(data.live_matches)) {
          setMatches(prev => {
            const newMatches = [...prev];
            data.live_matches.forEach((liveMatch: { id: number; home_score: number; away_score: number; status: string; elapsed: number; home_team?: string; away_team?: string; live_probs?: LiveProbs }) => {
              const lid = String(liveMatch.id);
              let idx = newMatches.findIndex(m => String(m.id) === lid);
              if (idx === -1 && liveMatch.home_team && liveMatch.away_team) {
                const h = liveMatch.home_team.trim().toLowerCase();
                const a = liveMatch.away_team.trim().toLowerCase();
                const nameHits = newMatches.filter(
                  m =>
                    m.home_team.trim().toLowerCase() === h &&
                    m.away_team.trim().toLowerCase() === a,
                );
                if (nameHits.length === 1) {
                  idx = newMatches.findIndex(
                    m =>
                      m.home_team.trim().toLowerCase() === h &&
                      m.away_team.trim().toLowerCase() === a,
                  );
                }
              }
              if (idx !== -1) {
                newMatches[idx] = {
                  ...newMatches[idx],
                  liveStatus: {
                    home_score: liveMatch.home_score,
                    away_score: liveMatch.away_score,
                    status: liveMatch.status,
                    elapsed: liveMatch.elapsed,
                    live_probs: liveMatch.live_probs,
                  }
                };
              }
            });
            return newMatches;
          });
        }
      } catch (err) {
        console.error(`Error fetching live scores from ${API_URL}/live:`, err);
      }
    };
    fetchLiveScores();
    const interval = setInterval(fetchLiveScores, pollMs);
    const onVis = () => {
      if (typeof document !== "undefined" && document.visibilityState === "visible") {
        fetchLiveScores();
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, []);

  // Batching state for background analysis to prevent rapid UI jumping

  // Removed redundant frontend background analyzer (now handled by smart polling + backend auto-analysis)

  const handleRefresh = async () => {
    if (loading) return;
    setLoading(true);
    setMatches([]);
    try {
      await fetch(`${API_URL}/refresh`, { method: "POST" });
      setTimeout(fetchMatches, 1000);
    } catch (err) {
      console.error(`Refresh error at ${API_URL}/refresh:`, err);
      setLoading(false);
    }
  };

  // Extract unqiue leagues for the filter
  const uniqueLeagues = useMemo(() => {
    const leagues = new Set<string>();
    matches.forEach(m => {
      if (m.league) leagues.add(m.league);
    });
    return ["All", ...Array.from(leagues).sort()];
  }, [matches]);

  // Filter matches based on search and selected league
  const filteredMatches = useMemo(() => {
    let result = matches;

    // 1. Filter by League
    if (selectedLeague !== "All") {
      result = result.filter(m => m.league === selectedLeague);
    }

    // 2. Filter by Search Query
    if (search.trim()) {
      const query = search.toLowerCase();
      const searchTerms = query.split(/\s+/).filter(Boolean);
      result = result.filter((m) => {
        const matchString = `${m.home_team} ${m.away_team} ${m.league}`.toLowerCase();
        return searchTerms.every(term => matchString.includes(term));
      });
    }

    return result;
  }, [matches, search, selectedLeague]);

  const selectedMatch = useMemo(
    () => filteredMatches.find((m) => m.id === selectedId) || null,
    [filteredMatches, selectedId]
  );

  const handleSelect = useCallback(async (id: string) => {
    const match = matches.find(m => m.id === id);
    if (!match) return;

    if (match.analyzed === false || match.error) {
      setAnalyzingId(id);
      try {
        const response = await fetch(`${API_URL}/analyze/${id}`);
        const { json: analyzedData, rawText, status } = await readJsonSafe<
          MatchData & { error?: string }
        >(response);

        if (analyzedData === null) {
          console.error(`API analyze (${status}):`, rawText.slice(0, 400));
          alert(
            `Erreur serveur (${status}). Réponse invalide : ${rawText.slice(0, 160)}…`,
          );
          setSelectedId(null);
        } else if (!analyzedData.error) {
          setMatches((prev) => prev.map((m) => (m.id === id ? analyzedData : m)));
          setSelectedId(id);
        } else {
          console.error("Failed to analyze:", analyzedData.error);
          alert(
            `Analyse impossible : ${analyzedData.error || "erreur serveur"}`,
          );
          setSelectedId(null);
        }
      } catch (err) {
        console.error("Error analyzing match:", err);
        setSelectedId(null);
      } finally {
        setAnalyzingId(null);
      }
    } else {
      setSelectedId(id);
    }
  }, [matches]);

  // Auto-select first match if current is null or filtered out
  useEffect(() => {
    if (filteredMatches.length > 0) {
      if (!selectedId || !filteredMatches.find(m => m.id === selectedId)) {
        handleSelect(filteredMatches[0].id);
      }
    } else {
      setSelectedId(null);
    }
  }, [filteredMatches, selectedId, handleSelect]);

  useEffect(() => {
    if (selectedId && detailsRef.current) {
      // Smooth scroll to the details view on smaller screens where it sits below the table
      if (window.innerWidth < 1024) {
        detailsRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  }, [selectedId]);

  const progressPercent = progress.total > 0 ? (progress.analyzed / progress.total) * 100 : 0;

  // Generate AI slips based on all matches, not just the filtered ones
  const aiSlips = useMemo(() => generateSlips(matches, valueThreshold), [matches, valueThreshold]);

  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-indigo-950 via-gray-950 to-slate-950 text-gray-100 font-sans">
      <header className="bg-slate-900/80 backdrop-blur-md border-b border-indigo-500/20 p-4 sticky top-0 z-20 shadow-lg shadow-indigo-900/20">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center">
              <Zap className="h-5 w-5 text-slate-300" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white">ValueBet AI</h1>
              <p className="text-xs text-slate-400 font-medium tracking-wide">Live Dashboard</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <AutocompleteSearch
              value={search}
              onChange={setSearch}
              matches={matches.map(m => ({ id: m.id, home_team: m.home_team, away_team: m.away_team, league: m.league }))}
              onSelectResult={(id) => {
                setSelectedId(id);
              }}
            />

            <button
              onClick={handleRefresh}
              disabled={loading}
              className={`p-2 rounded-lg border flex items-center gap-2 text-xs font-semibold transition-all ${loading ? 'bg-slate-800 border-slate-700 text-slate-500 cursor-not-allowed' : 'bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700 hover:text-white'}`}
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline">Scanner</span>
            </button>
          </div>
        </div>
      </header>

      {/* Progress Bar Container */}
      <div className={`transition-all duration-500 overflow-hidden ${loading ? "max-h-20 opacity-100" : "max-h-0 opacity-0"}`}>
        <ProgressBar progress={progressPercent} statusText={progress.status_text} />
      </div>

      {demoMode && (
        <div className="bg-amber-950/90 border-b border-amber-600/50 text-amber-100 text-center text-sm font-semibold py-2.5 px-4">
          Mode démonstration : aucun match réel n&apos;a été fourni par les APIs. Les analyses sont sur données d&apos;exemple — ne pas utiliser pour parier.
        </div>
      )}

      <main className="max-w-7xl mx-auto px-4 py-8 space-y-8">

        {/* Main Tab Navigation */}
        <div className="flex bg-slate-900/80 p-1.5 rounded-xl border border-slate-800 w-full sm:w-fit mx-auto mb-8 relative z-10 shadow-lg">
          <button
            onClick={() => setActiveTab("upcoming")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'upcoming' ? 'text-white bg-indigo-500 shadow-[0_0_15px_rgba(99,102,241,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Matchs à Venir
          </button>
          <button
            onClick={() => setActiveTab("portfolios")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'portfolios' ? 'text-white bg-purple-500 shadow-[0_0_15px_rgba(168,85,247,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Combinés Optimisés
          </button>
          <button
            onClick={() => setActiveTab("results")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'results' ? 'text-white bg-emerald-500 shadow-[0_0_15px_rgba(16,185,129,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Résultats (Vérité)
          </button>
          <button
            onClick={() => setActiveTab("backtest")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'backtest' ? 'text-white bg-blue-500 shadow-[0_0_15px_rgba(59,130,246,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Backtest & IA
          </button>
          <button
            onClick={() => setActiveTab("surebets")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'surebets' ? 'text-black bg-yellow-400 shadow-[0_0_15px_rgba(250,204,21,0.5)]' : 'text-slate-400 hover:text-yellow-400 hover:bg-slate-800'}`}
          >
            Scanner Surebets
          </button>
          <button
            onClick={() => setActiveTab("performance")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'performance' ? 'text-white bg-pink-500 shadow-[0_0_15px_rgba(236,72,153,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Performance Alpha
          </button>
          <button
            onClick={() => setActiveTab("alpha")}
            className={`flex-1 sm:flex-none px-8 py-2.5 rounded-lg text-sm font-bold transition-all relative ${activeTab === 'alpha' ? 'text-white bg-indigo-600 shadow-[0_0_15px_rgba(79,70,229,0.5)]' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
          >
            Alpha Predator
          </button>
        </div>

        {activeTab === "upcoming" ? (
          <>
            {/* Dynamic League Filters */}
            {uniqueLeagues.length > 1 && (
              <div className="flex overflow-x-auto pb-2 scrollbar-thin scrollbar-thumb-indigo-500/50 scrollbar-track-translate-y-1 gap-2">
                {uniqueLeagues.map((league) => (
                  <button
                    key={league}
                    onClick={() => setSelectedLeague(league)}
                    className={`whitespace-nowrap px-4 py-1.5 rounded-full text-xs font-bold transition-all border ${selectedLeague === league
                      ? 'bg-indigo-500 text-white border-indigo-400 shadow-[0_0_10px_rgba(99,102,241,0.5)]'
                      : 'bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700 hover:text-white'
                      }`}
                  >
                    {league === "All" ? "Toutes les Compétitions" : league}
                  </button>
                ))}
              </div>
            )}

            {/* Threshold Slider Container */}
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between bg-gray-900 border border-gray-800 p-4 rounded-xl shadow-lg gap-4">
              <div>
                <h3 className="text-sm font-bold text-gray-300">Sensibilité ValueBet</h3>
                <p className="text-xs text-gray-500">Ajustez le seuil d&apos;exigence (Edge minimum vs Bookmaker)</p>
              </div>
              <div className="flex items-center gap-4 w-full sm:w-auto">
                <input
                  type="range"
                  min="-0.05"
                  max="0.15"
                  step="0.005"
                  value={valueThreshold}
                  onChange={(e) => setValueThreshold(parseFloat(e.target.value))}
                  className="flex-1 sm:w-48 h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-emerald-500"
                />
                <span className="text-lg font-black text-emerald-400 w-16 text-right">
                  {valueThreshold > 0 ? '+' : ''}{(valueThreshold * 100).toFixed(1)}%
                </span>
              </div>
            </div>

            <StatsBar matches={filteredMatches} valueThreshold={valueThreshold} />

            <AISlipsPanel slips={aiSlips} />

            <div className="flex flex-col xl:flex-row gap-8 items-start">
              <div className="w-full xl:w-[60%] 2xl:w-[70%] bg-slate-900/60 backdrop-blur-sm rounded-2xl border border-indigo-500/20 shadow-[0_0_30px_rgba(99,102,241,0.05)] flex flex-col h-[700px] relative overflow-hidden flex-shrink-0">
                {analyzingId && (
                  <div className="absolute inset-0 z-20 bg-gray-950/80 backdrop-blur-sm flex flex-col items-center justify-center rounded-2xl border border-indigo-500/30">
                    <Zap className="h-12 w-12 text-indigo-500 mb-4 animate-pulse" />
                    <p className="font-semibold text-lg text-white">Analyse ultra-rapide en cours...</p>
                    <p className="text-sm text-gray-400 mt-2">Calcul des ValueBets pour ce match</p>
                  </div>
                )}
                {filteredMatches.length > 0 ? (
                  <MatchTable matches={filteredMatches} onSelect={handleSelect} selectedId={selectedId} valueThreshold={valueThreshold} />
                ) : (
                  <div className="flex-1 flex flex-col items-center justify-center text-gray-400 p-8 text-center">
                    {loading ? (
                      <>
                        <Zap className="h-12 w-12 text-indigo-500/50 mb-4 animate-pulse" />
                        <p className="font-semibold text-lg text-gray-300">L&apos;IA de pointe analyse le marché...</p>
                        <p className="text-sm text-gray-500 mt-2 max-w-sm">Cela prend environ 20 secondes pour collecter, croiser et calculer les ValueBets des matchs majeurs.</p>
                      </>
                    ) : (
                      <>
                        <Search className="h-10 w-10 text-gray-600 mb-3" />
                        <p className="font-semibold">Aucun résultat trouvé</p>
                        <p className="text-sm mt-1">Essayez une autre recherche.</p>
                      </>
                    )}
                  </div>
                )}
              </div>

              <div className="w-full xl:w-[40%] 2xl:w-[30%] xl:sticky xl:top-28" ref={detailsRef}>
                {selectedMatch ? (
                  <div className="rounded-2xl border border-indigo-500/20 bg-slate-900/60 backdrop-blur-sm p-6 shadow-[0_0_30px_rgba(99,102,241,0.1)] relative">
                    <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-gray-800 border border-gray-700 rounded-full p-1 shadow-lg xl:hidden">
                      <ChevronDown className="h-4 w-4 text-emerald-500 animate-bounce" />
                    </div>
                    <MatchDetail match={selectedMatch} valueThreshold={valueThreshold} />
                  </div>
                ) : (
                  <div className="rounded-2xl border border-dashed border-gray-800 bg-gray-900/50 p-10 text-center text-gray-500 h-[700px] flex items-center justify-center">
                    <p className="text-sm font-medium">Sélectionnez un match ou patientez que l&apos;analyse se termine.</p>
                  </div>
                )}
              </div>
            </div>
          </>
        ) : activeTab === "portfolios" ? (
          <PortfolioSlips />
        ) : activeTab === "results" ? (
          <ResultsDashboard />
        ) : activeTab === "backtest" ? (
          <BacktestDashboard />
        ) : activeTab === "performance" ? (
          <PerformanceTab />
        ) : activeTab === "alpha" ? (
          <AlphaDashboard />
        ) : (
          <SurebetsDashboard />
        )}
      </main>
      <AIChatPanel />
    </div>
  );
}
