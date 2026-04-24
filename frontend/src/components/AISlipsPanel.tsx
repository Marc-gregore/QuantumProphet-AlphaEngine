import React from 'react';
import { BetSlip } from '@/lib/slipGenerator';
import { ShieldCheck, Target, Zap } from 'lucide-react';

interface Props {
    slips: BetSlip[];
}

export default function AISlipsPanel({ slips }: Props) {
    if (!slips || slips.length === 0) return null;

    return (
        <div className="w-full mb-8">
            <h2 className="text-xl font-black text-white mb-1 flex items-center gap-2">
                🧠 Caisse IA <span className="text-sm font-normal text-gray-400 border border-gray-700 bg-gray-800/50 px-2 rounded-full">Fiches Auto-Générées</span>
            </h2>
            <p className="text-[11px] text-slate-500 mb-4 max-w-4xl leading-relaxed">
                <strong className="text-slate-400">Génération :</strong> pour chaque match éligible, le moteur choisit{" "}
                <strong className="text-slate-400">une seule jambe</strong> (celle avec le meilleur score sécurité = proba × 1,5 + edge × 100) parmi 1X2, double chance si cote book {" > "} 1,01, total IA recommandé, ou à défaut O1,5 / BTTS / O2,5 si cotes présentes. Seuil d&apos;entrée : edge &gt; seuil ValueBet ou proba &gt; 65&nbsp;%.
                <span className="block mt-2 text-slate-600">
                    <strong className="text-slate-500">Éligibilité :</strong> analyse OK, pas CRITICAL, somme des probas 1X2 entre 85–115&nbsp;%, cotes 1X2 réelles.{" "}
                    <strong className="text-slate-500">Béton &amp; Équilibre :</strong> fenêtre <strong className="text-slate-500">48 h</strong> entre coups d&apos;envoi ; Équilibre plafonne la cote combinée (~22). <strong className="text-slate-500">Jackpot :</strong> toutes les jambes value du scan, tri edge.
                </span>
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {slips.map((slip, index) => {
                    // Choose icon based on index
                    let Icon = ShieldCheck;
                    if (index === 1) Icon = Target;
                    if (index === 2) Icon = Zap;

                    return (
                        <div key={slip.id} className={`bg-gradient-to-br ${slip.colorClass} border rounded-2xl p-4 flex flex-col justify-between overflow-hidden relative`}>
                            {/* Decorative blur */}
                            <div className="absolute -top-10 -right-10 w-32 h-32 bg-white/5 rounded-full blur-2xl"></div>

                            <div className="relative z-10">
                                <div className="flex items-center gap-2 mb-1">
                                    <Icon className="w-5 h-5" />
                                    <h3 className="font-bold text-lg text-white">{slip.name}</h3>
                                </div>
                                <p className="text-xs text-white/60 mb-4">{slip.description}</p>

                                <div className="space-y-2 mb-4">
                                    {slip.picks.map((pick, i) => (
                                        <div key={i} className="bg-black/30 rounded-lg p-2 text-xs border border-white/10">
                                            <div className="flex justify-between items-center mb-1">
                                                <span className="text-white/50">{pick.homeTeam} vs {pick.awayTeam}</span>
                                                {pick.dataStatus === 'PARTIAL' && (
                                                    <span className="bg-blue-500/20 text-blue-400 text-[8px] px-1 rounded border border-blue-500/30 font-bold uppercase tracking-tighter">Données H2H</span>
                                                )}
                                                {pick.dataStatus === 'CRITICAL' && (
                                                    <span className="bg-orange-500/20 text-orange-400 text-[8px] px-1 rounded border border-orange-500/30 font-bold uppercase tracking-tighter">Données Limitées</span>
                                                )}
                                            </div>
                                            <div className="flex justify-between items-center">
                                                <span className="font-semibold text-white">{pick.label}</span>
                                                <span className="font-mono text-white/80">@{pick.odd.toFixed(2)}</span>
                                            </div>
                                        </div>
                                    ))}
                                    {slip.picks.length === 0 && (
                                        <div className="text-xs text-white/40 italic py-2 text-center">Pas assez de données sûres pour cette fiche.</div>
                                    )}
                                </div>
                            </div>

                            <div className="relative z-10 bg-black/40 rounded-xl p-3 border border-white/10 mt-2 space-y-2">
                                {slip.picks.length > 0 && slip.totalProb > 0 && slip.totalProb < 1 && (
                                    <div className="text-[10px] text-amber-200/80">
                                        P(combiné, indép.) ≈ {(slip.totalProb * 100).toFixed(2)}% — hypothèse optimiste si même ligue.
                                    </div>
                                )}
                                <div className="flex justify-between items-center">
                                    <div className="flex flex-col">
                                        <span className="text-[10px] text-white/50 uppercase tracking-widest">Cote Totale</span>
                                        <span className="text-xl font-black text-white">
                                            {slip.totalOdd > 1 ? slip.totalOdd.toFixed(2) : '-'}
                                        </span>
                                    </div>
                                    <div className="flex flex-col items-end">
                                        <span className="text-[10px] text-white/50 uppercase tracking-widest flex items-center gap-1 text-right max-w-[140px]">
                                            Gain brut si tout gagne <span className="text-[8px] bg-white/10 px-1 rounded shrink-0">10€</span>
                                        </span>
                                        <span className="text-lg font-bold text-white">
                                            {slip.totalOdd > 1 ? `€${slip.grossPayout10.toFixed(2)}` : '-'}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
