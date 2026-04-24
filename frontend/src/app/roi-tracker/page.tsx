"use client";

import React, { useEffect, useState } from "react";
import { 
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area
} from "recharts";
import { 
  TrendingUp, DollarSign, Target, BarChart3, ArrowBigUp, 
  ArrowBigDown, Activity, ShieldCheck, Wallet
} from "lucide-react";
import { API_URL } from "@/lib/api";
import { readJsonSafe } from "@/lib/http";

const API_BASE = API_URL;

export default function ROITracker() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/history/stats`)
      .then(async (res) => {
        const { json, rawText, status } = await readJsonSafe<any>(res);
        if (json === null) {
          throw new Error(`Réponse invalide (HTTP ${status}) : ${rawText.slice(0, 200).trim() || "corps vide"}`);
        }
        setStats(json);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error fetching ROI stats:", err);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#07090f] text-white flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-cyan-500"></div>
      </div>
    );
  }


  return (
    <div className="min-h-screen bg-[#07090f] text-slate-200 p-4 md:p-8 font-sans">
      {/* Header */}
      <div className="max-w-7xl mx-auto mb-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-white flex items-center gap-2 tracking-tight">
            <BarChart3 className="text-cyan-400" />
            ROI <span className="text-cyan-400">Tracker</span>
          </h1>
          <p className="text-slate-400 mt-1">Performance analytique et progression de bankroll en temps réel.</p>
        </div>
        <div className="flex items-center gap-3 bg-slate-900/50 p-2 rounded-xl border border-slate-800/50 backdrop-blur-sm">
          <div className="p-2 bg-cyan-500/20 rounded-lg">
             <ShieldCheck className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <p className="text-[10px] uppercase text-slate-500 font-bold tracking-wider">SYSTEM STATUS</p>
            <p className="text-xs text-emerald-400 font-medium">Mega Upgrade V32 Active</p>
          </div>
        </div>
      </div>

      {/* Grid Stats */}
      <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-10">
        <StatCard 
          title="Bankroll Actuelle" 
          value={`${stats.current_bankroll}€`} 
          sub="Capital total disponible"
          icon={<Wallet className="text-cyan-400" />}
          trend={stats.pnl >= 0 ? "up" : "down"}
        />
        <StatCard 
          title="Profit & Loss Total" 
          value={`${stats.pnl >= 0 ? '+' : ''}${stats.pnl}€`} 
          sub="Bénéfice net réalisé"
          icon={<DollarSign className={stats.pnl >= 0 ? "text-emerald-400" : "text-rose-400"} />}
          trend={stats.pnl >= 0 ? "up" : "down"}
          active={true}
        />
        <StatCard 
          title="ROI Global" 
          value={`${stats.roi}%`} 
          sub="Rendement sur investissement"
          icon={<Target className="text-purple-400" />}
          trend={stats.roi >= 0 ? "up" : "down"}
        />
        <StatCard 
          title="Win Rate" 
          value={`${stats.win_rate}%`} 
          sub={`${stats.total_bets} paris terminés`}
          icon={<Activity className="text-amber-400" />}
        />
      </div>

      {/* Main Charts Overlay */}
      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Bankroll Progression */}
        <div className="lg:col-span-2 bg-[#0c111d] rounded-2xl border border-slate-800/50 p-6 shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-cyan-500 to-blue-500"></div>
          <h3 className="text-lg font-semibold text-white mb-6 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-cyan-400" />
            Progression du Capital
          </h3>
          <div className="h-[350px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats.history}>
                <defs>
                  <linearGradient id="colorBr" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis 
                   dataKey="date" 
                   stroke="#64748b" 
                   fontSize={12} 
                   tickLine={false} 
                   axisLine={false}
                   tick={{ fill: '#64748b' }}
                />
                <YAxis 
                   stroke="#64748b" 
                   fontSize={12} 
                   tickLine={false} 
                   axisLine={false}
                   tick={{ fill: '#64748b' }}
                />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px' }}
                  itemStyle={{ color: '#22d3ee' }}
                />
                <Area 
                  type="monotone" 
                  dataKey="bankroll" 
                  stroke="#06b6d4" 
                  strokeWidth={3}
                  fillOpacity={1} 
                  fill="url(#colorBr)" 
                  animationDuration={1500}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent P&L Breakdown */}
        <div className="bg-[#0c111d] rounded-2xl border border-slate-800/50 p-6 shadow-2xl">
          <h3 className="text-lg font-semibold text-white mb-6">Derniers Mouvements</h3>
          <div className="space-y-4 max-h-[350px] overflow-y-auto pr-2 custom-scrollbar text-sm">
            {stats.history.slice(1).reverse().map((bet: any, idx: number) => (
              <div key={idx} className="flex items-center justify-between p-3 rounded-xl bg-slate-900/40 border border-slate-800/30">
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg ${bet.profit >= 0 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'}`}>
                    {bet.profit >= 0 ? <ArrowBigUp className="w-4 h-4" /> : <ArrowBigDown className="w-4 h-4" />}
                  </div>
                  <div>
                    <p className="font-medium text-slate-200">{bet.type}</p>
                    <p className="text-[10px] text-slate-500">{bet.date}</p>
                  </div>
                </div>
                <div className={`font-mono font-bold ${bet.profit >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {bet.profit >= 0 ? '+' : ''}{bet.profit}€
                </div>
              </div>
            ))}
            {stats.history.length <= 1 && (
               <div className="text-center py-10 text-slate-500 italic">Aucun historique disponible.</div>
            )}
          </div>
        </div>
      </div>
      
      {/* Footer Branding */}
      <div className="max-w-7xl mx-auto mt-12 text-center">
        <div className="inline-flex items-center gap-2 px-4 py-1 rounded-full bg-slate-900 border border-slate-800 text-[10px] text-slate-500 uppercase tracking-widest font-bold">
           AI Engine Powered by Sniper V32
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, sub, icon, trend, active = false }: any) {
  return (
    <div className={`p-6 rounded-2xl border ${active ? 'border-cyan-500/30 bg-[#0c111d]' : 'border-slate-800/50 bg-[#0c111d]'} shadow-xl relative group hover:border-cyan-500/50 transition-all duration-300`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">{title}</p>
          <h4 className="text-2xl font-bold text-white mb-1 group-hover:text-cyan-400 transition-colors">{value}</h4>
          <p className="text-xs text-slate-400">{sub}</p>
        </div>
        <div className="p-3 bg-slate-900 rounded-xl border border-slate-800 group-hover:scale-110 transition-transform duration-300">
          {icon}
        </div>
      </div>
      {trend && (
        <div className={`absolute bottom-6 right-6 text-[10px] font-bold px-2 py-0.5 rounded-md ${trend === 'up' ? 'text-emerald-400 bg-emerald-400/10' : 'text-rose-400 bg-rose-400/10'}`}>
          {trend === 'up' ? '↗' : '↘'}
        </div>
      )}
    </div>
  );
}
