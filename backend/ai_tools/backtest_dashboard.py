import pandas as pd
import numpy as np
import os

RESULTS_CSV = "backtest_results.csv"
OUTPUT_PNG = "backtest_performance.png"

def generate_dashboard():
    print("📊 GENERATING BACKTEST DASHBOARD...")
    
    if not os.path.exists(RESULTS_CSV):
        print(f"❌ '{RESULTS_CSV}' introuvable. Lancez le backtest d'abord.")
        return
        
    df = pd.read_csv(RESULTS_CSV)
    
    # Calculate more metrics
    df['cumulative_profit'] = df['profit'].cumsum()
    df['drawdown'] = (df['bankroll'].cummax() - df['bankroll']) / df['bankroll'].cummax()
    
    try:
        import matplotlib.pyplot as plt
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10), gridspec_kw={'height_ratios': [2, 1]})
        
        # Plot Bankroll
        ax1.plot(df.index, df['bankroll'], color='#00ff88', linewidth=2, label='Bankroll (€)')
        ax1.fill_between(df.index, df['bankroll'], INITIAL_BANKROLL if 'INITIAL_BANKROLL' in locals() else 1000, color='#00ff88', alpha=0.1)
        ax1.set_title("DEEP INTEL - Bankroll Performance (V2)", fontsize=14, fontweight='bold', color='white')
        ax1.set_ylabel("Bankroll (€)", color='white')
        ax1.grid(True, alpha=0.2, linestyle='--')
        ax1.legend()
        
        # Plot Drawdown
        ax2.fill_between(df.index, 0, df['drawdown'] * 100, color='#ff4444', alpha=0.3, label='Drawdown (%)')
        ax2.set_ylabel("Drawdown (%)", color='white')
        ax2.set_xlabel("Nombre de Paris", color='white')
        ax2.invert_yaxis()
        ax2.grid(True, alpha=0.2, linestyle='--')
        ax2.legend()
        
        # Styling
        fig.patch.set_facecolor('#111111')
        for ax in [ax1, ax2]:
            ax.set_facecolor('#1a1a1a')
            ax.tick_params(colors='white')
            for spine in ax.spines.values():
                spine.set_color('#444444')
        
        plt.tight_layout()
        plt.savefig(OUTPUT_PNG, facecolor=fig.get_facecolor(), edgecolor='none')
        print(f"✅ Dashboard sauvegardé sous '{OUTPUT_PNG}'")
        
    except ImportError:
        print("⚠️ 'matplotlib' n'est pas installé. Génération de statistiques texte à la place.")
        
        print("\n📈 STATISTIQUES DÉTAILLÉES :")
        print(f"  Nombre de paris : {len(df)}")
        print(f"  Profit Moyen / Pari : {df['profit'].mean():.2f} €")
        print(f"  Plus gros gain : {df['profit'].max():.2f} €")
        print(f"  Plus grosse perte : {df['profit'].min():.2f} €")
        print(f"  Max Drawdown : {df['drawdown'].max()*100:.1f}%")
        
        # Simple ASCII Chart
        print("\n📊 COURBE DE PROFIT (Simplifiée) :")
        steps = 10
        chunk_size = len(df) // steps
        for i in range(steps):
            idx = (i+1) * chunk_size - 1
            if idx >= len(df): idx = len(df) - 1
            val = df['bankroll'].iloc[idx]
            bar = "█" * int((val / df['bankroll'].max()) * 40)
            print(f" Pari {(i+1)*chunk_size:3} | {bar} {val:,.0f}€")

if __name__ == "__main__":
    generate_dashboard()

