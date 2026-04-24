import Link from 'next/link';

export default function LegalNotice() {
    return (
        <div className="min-h-screen bg-slate-950 text-slate-300 py-12 px-4 sm:px-6 lg:px-8">
            <div className="max-w-3xl mx-auto">
                <div className="mb-8">
                    <Link href="/" className="text-indigo-400 hover:text-indigo-300 transition-colors flex items-center gap-2 text-sm font-medium">
                        ← Retour à l&apos;application
                    </Link>
                </div>

                <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-xl">
                    <h1 className="text-3xl font-black text-white mb-8 tracking-tight">Mentions Légales &amp; Conditions d&apos;Utilisation</h1>

                    <div className="space-y-8 text-sm leading-relaxed">
                        <section>
                            <h2 className="text-lg font-bold text-white mb-3">1. Éditeur de l'application et Propriété Intellectuelle</h2>
                            <p className="text-slate-400">
                                L&apos;application ValueBet Pro est éditée par <strong>Kerry Marc Gregore Dumay</strong>, désigné ci-après comme &quot;l&apos;Éditeur&quot;.
                                <br /><br />
                                La présente application, son code source, ses algorithmes d&apos;Intelligence Artificielle (incluant les modèles de Machine Learning XGBoost et les modèles mathématiques de Loi de Poisson), son design, son interface utilisateur et l&apos;ensemble des éléments qui la composent sont la propriété exclusive et intégrale de l&apos;Éditeur. Toute reproduction, distribution, modification ou utilisation non autorisée du code ou des algorithmes, que ce soit à des fins commerciales ou non professionnelles, est strictement interdite sans le consentement explicite de <strong>Kerry Marc Gregore Dumay</strong>.
                            </p>
                        </section>

                        <section>
                            <h2 className="text-lg font-bold text-white mb-3">2. Origine et Légalité des Données</h2>
                            <p className="text-slate-400">
                                L&apos;utilisation des données au sein de cette application s&apos;effectue dans un cadre strictement légal. Les statistiques sportives, les cotes de paris et les informations sur les matchs en direct sont obtenues via des abonnements aux API officielles et publiques (telles que API-Football, The-Odds-API), conformément à leurs Conditions Générales d&apos;Utilisation respectives (TOS). Les données sont employées à des fins d&apos;analyse statistique et de modélisation mathématique interne. L&apos;application ne procède à aucune redistribution commerciale brute de ces données tierces.
                            </p>
                        </section>

                        <section>
                            <h2 className="text-lg font-bold text-white mb-3">3. Nature des Prédictions et Limitation de Responsabilité</h2>
                            <p className="text-slate-400">
                                L'application fournit des analyses algorithmiques, des probabilités mathématiques (ADN Tactique) et des suggestions d'opportunités ("Value Bets") à titre <strong>purement informatif et consultatif</strong>.
                                <br /><br />
                                <strong className="text-red-400">Avertissement de risque :</strong> Les paris sportifs comportent des risques financiers importants. L'application et son Éditeur ne peuvent garantir l'exactitude absolue des prédictions ni garantir des gains financiers. L'utilisateur assume l'entière responsabilité de ses décisions financières et des paris qu'il place auprès d'opérateurs tiers. En aucun cas <strong>Kerry Marc Gregore Dumay</strong> ne pourra être tenu responsable de toute perte financière, manque à gagner ou dommage direct ou indirect découlant de l'utilisation des recommandations générées.
                            </p>
                        </section>

                        <section>
                            <h2 className="text-lg font-bold text-white mb-3">4. Jeu Responsable</h2>
                            <p className="text-slate-400">
                                Les paris sportifs doivent rester un divertissement. Si vous éprouvez des difficultés à contrôler votre pratique de jeu ou si cela affecte votre quotidien, nous vous encourageons vivement à consulter des services d&apos;aide locaux (ex: Joueurs Info Service au 09 74 75 13 13 en France). L&apos;utilisation de cette application est réservée aux personnes majeures selon la législation de leur pays de résidence.
                            </p>
                        </section>

                        <section>
                            <h2 className="text-lg font-bold text-white mb-3">5. Confidentialité et Traitement des Données</h2>
                            <p className="text-slate-400">
                                L&apos;application fonctionne majoritairement en environnement local / privé. Aucune donnée personnelle d&apos;utilisateur n&apos;est collectée, vendue ou monétisée à des tiers. Les profils tactiques et historiques de matchs sont purgés périodiquement de manière automatique pour assurer la stricte hygiène des données.
                            </p>
                        </section>
                    </div>

                    <div className="mt-12 pt-8 border-t border-slate-800 text-center text-xs text-slate-500">
                        Dernière mise à jour : Février 2026. <br />
                        Tous droits réservés © {new Date().getFullYear()}
                    </div>
                </div>
            </div>
        </div>
    );
}
