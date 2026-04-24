import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import { TrendingUp, TrendingDown, DollarSign, Activity, Target, ShieldAlert, Play } from 'lucide-react';
import { API_URL } from '@/lib/api';
import { readJsonSafe } from '@/lib/http';

export default function BacktestDashboard() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSimulation = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_URL}/simulate-season`);
      const { json: result, rawText, status } = await readJsonSafe<{
        error?: string;
        metrics?: Record<string, unknown>;
        equity_curve?: unknown[];
      }>(response);
      if (result === null) {
        setError(
          `Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`,
        );
      } else if (result.error) {
        setError(result.error);
      } else {
        setData(result);
      }
    } catch (err) {
      console.error("Simulation error:", err);
      setError("Impossible de lancer la simulation. Vérifiez que le backend tourne et que ml_dataset.csv est présent.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runSimulation();
  }, []);

  if (loading && !data) {
    return (
      <div className="flex flex-col items-center justify-center p-20 text-gray-400">
        <Play className="h-12 w-12 text-indigo-500 mb-4 animate-bounce" />
        <h3 className="text-xl font-bold text-white mb-2">Simulation en cours...</h3>
        <p>Entraînement XGBoost sur 80&nbsp;% du jeu de données, test chronologique sur 20&nbsp;% (sans fuite).</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 bg-red-900/20 border border-red-500/30 rounded-2xl text-red-400 flex flex-col items-center">
        <ShieldAlert className="h-10 w-10 mb-4" />
        <p className="font-semibold">{error}</p>
        <button onClick={runSimulation} className="mt-4 px-4 py-2 bg-red-500/20 hover:bg-red-500/40 rounded-lg transition-colors">
          Réessayer
        </button>
      </div>
    );
  }

  if (!data || !data.metrics) return null;

  const m = data.metrics;
  const isProfitable = m.total_profit > 0;

  return (
    <div className="space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between border-b border-gray-800 pb-4">
        <div>
          <h2 className="text-2xl font-black text-white flex items-center gap-2">
            <Activity className="h-6 w-6 text-indigo-400" />
            Laboratoire de Backtest (Saison Complète)
          </h2>
          <p className="text-gray-400 text-sm mt-1">Validation de l'IA sur données historiques réelles.</p>
        </div>
        <button 
          onClick={runSimulation}
          disabled={loading}
          className="mt-4 sm:mt-0 flex items-center gap-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-800 rounded-xl font-bold text-white transition-all shadow-lg shadow-indigo-900/30"
        >
          <Play className={`h-4 w-4 ${loading ? 'animate-pulse' : ''}`} />
          {loading ? 'Simulation...' : 'Relancer'}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-2xl">
          <div className="flex items-center gap-2 text-slate-400 mb-2">
            <DollarSign className="h-4 w-4" />
            <span className="text-sm font-semibold uppercase tracking-wider">Profit net</span>
          </div>
          <div className={`text-3xl font-black ${isProfitable ? 'text-emerald-400' : 'text-rose-400'}`}>
            {m.total_profit > 0 ? '+' : ''}{m.total_profit}€
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-2xl">
          <div className="flex items-center gap-2 text-slate-400 mb-2">
            {isProfitable ? <TrendingUp className="h-4 w-4" /> : <TrendingDown className="h-4 w-4" />}
            <span className="text-sm font-semibold uppercase tracking-wider">R.O.I</span>
          </div>
          <div className={`text-3xl font-black ${isProfitable ? 'text-emerald-400' : 'text-rose-400'}`}>
            {m.roi > 0 ? '+' : ''}{m.roi}%
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-2xl">
          <div className="flex items-center gap-2 text-slate-400 mb-2">
            <Target className="h-4 w-4" />
            <span className="text-sm font-semibold uppercase tracking-wider">Hit Rate</span>
          </div>
          <div className="text-3xl font-black text-white">
            {m.hit_rate}%
            <span className="text-sm text-slate-500 font-medium ml-2">({m.bets_placed} paris placés)</span>
          </div>
        </div>

        <div className="bg-slate-900/60 border border-slate-800 p-5 rounded-2xl">
          <div className="flex items-center gap-2 text-slate-400 mb-2">
            <ShieldAlert className="h-4 w-4" />
            <span className="text-sm font-semibold uppercase tracking-wider">Max Drawdown</span>
          </div>
          <div className="text-3xl font-black text-rose-400">
            -{m.max_drawdown}%
          </div>
        </div>
      </div>

      {/* Equity Curve Chart */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl h-[500px] flex flex-col">
        <h3 className="text-lg font-bold text-white mb-6">Courbe de Capitaux (Equity Curve)</h3>
        <div className="flex-1 w-full min-h-0">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.equity_curve} margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
              <XAxis 
                dataKey="match" 
                stroke="#64748b" 
                tick={{fill: '#64748b', fontSize: 12}}
                tickLine={false}
                axisLine={false}
                minTickGap={30}
              />
              <YAxis 
                domain={['auto', 'auto']} 
                stroke="#64748b" 
                tick={{fill: '#64748b', fontSize: 12}}
                tickLine={false}
                axisLine={false}
                tickFormatter={(val) => `${val}€`}
              />
              <Tooltip 
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', color: '#f8fafc' }}
                itemStyle={{ color: '#818cf8', fontWeight: 'bold' }}
                labelStyle={{ color: '#94a3b8', marginBottom: '8px' }}
                formatter={(value: any) => [`${value}€`, 'Capital']}
                labelFormatter={(label) => `Pari n°${label}`}
              />
              <ReferenceLine y={m.initial_capital} stroke="#ef4444" strokeDasharray="3 3" opacity={0.5} />
              <Line 
                type="monotone" 
                dataKey="capital" 
                stroke="#818cf8" 
                strokeWidth={3}
                dot={false}
                activeDot={{ r: 6, fill: '#818cf8', stroke: '#312e81', strokeWidth: 2 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
