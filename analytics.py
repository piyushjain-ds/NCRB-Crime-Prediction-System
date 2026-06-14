# analytics.py - generates all charts from MySQL data
# charts are saved as PNG files in static/charts/
# called automatically when user visits /dashboard

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # needed so matplotlib doesn't try to open a window
import matplotlib.pyplot as plt
import mysql.connector
import sys

try:
    import pymysqlpassward
except ImportError:
    print("Error: 'pymysqlpassward.py' module missing.")
    sys.exit(1)

os.makedirs('static/charts', exist_ok=True)

# colour constants
BLUE   = '#4A90D9'
RED    = '#E05C5C'
ORANGE = '#F5A623'
PURPLE = '#9B59B6'


def get_db():
    credentials = pymysqlpassward.get_db_credentials()
    conn = mysql.connector.connect(
        host=credentials["host"], 
        user=credentials["username"],
        password=credentials["password"], 
        database='crimedb'
    )
    return conn


def run_query(sql):
    conn = get_db()
    df = pd.read_sql(sql, conn)
    conn.close()
    return df


# Chart 1: total IPC crimes by state - horizontal bar
def chart_crimes_by_state():
    df = run_query("""
        SELECT state_ut, SUM(total_ipc_crimes) AS total
        FROM crimes
        GROUP BY state_ut
        ORDER BY total DESC
        LIMIT 12
    """)

    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(df)))[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(df['state_ut'], df['total'], color=colors)
    ax.invert_yaxis()
    ax.set_xlabel('Total IPC Crimes')
    ax.set_title('Total IPC Crimes by State/UT', fontweight='bold')
    ax.grid(axis='x', linestyle='--', alpha=0.4)

    for bar, val in zip(bars, df['total']):
        ax.text(bar.get_width() + 200,
                bar.get_y() + bar.get_height() / 2,
                f'{int(val):,}', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('static/charts/by_state.png', dpi=120, bbox_inches='tight')
    plt.close()


# Chart 2: crime trend over years - dual axis line chart
def chart_trend_by_year():
    df = run_query("""
        SELECT year,
               SUM(total_ipc_crimes) AS total_crimes,
               SUM(murder) AS murders,
               SUM(theft)  AS thefts
        FROM crimes
        GROUP BY year
        ORDER BY year
    """)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df['year'], df['total_crimes'], marker='o', color=RED,
            linewidth=2.5, markersize=6, label='Total IPC Crimes')

    ax2 = ax.twinx()
    ax2.plot(df['year'], df['murders'], marker='s', color=ORANGE,
             linewidth=2, markersize=5, linestyle='--', label='Murders')
    ax2.plot(df['year'], df['thefts'], marker='^', color=BLUE,
             linewidth=2, markersize=5, linestyle=':', label='Thefts')

    ax.set_xlabel('Year')
    ax.set_ylabel('Total IPC Crimes', color=RED)
    ax2.set_ylabel('Individual Crime Count', color=ORANGE)
    ax.set_title('Crime Trends Over Years (NCRB)', fontweight='bold')
    ax.tick_params(axis='y', labelcolor=RED)
    ax2.tick_params(axis='y', labelcolor=ORANGE)

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=9)
    ax.grid(axis='y', linestyle='--', alpha=0.3)

    plt.tight_layout()
    plt.savefig('static/charts/by_year.png', dpi=120, bbox_inches='tight')
    plt.close()


# Chart 3: crime type totals - all India horizontal bar
def chart_crime_type_breakdown():
    df = run_query("""
        SELECT
          SUM(murder)       AS Murder,
          SUM(rape)         AS Rape,
          SUM(kidnapping)   AS Kidnapping,
          SUM(dacoity)      AS Dacoity,
          SUM(robbery)      AS Robbery,
          SUM(burglary)     AS Burglary,
          SUM(theft)        AS Theft,
          SUM(riots)        AS Riots,
          SUM(cheating)     AS Cheating,
          SUM(dowry_deaths) AS DowryDeaths,
          SUM(arson)        AS Arson,
          SUM(hurt)         AS Hurt
        FROM crimes
    """)

    crime_totals = df.iloc[0].sort_values(ascending=True)
    colors = [RED if v == crime_totals.max() else BLUE for v in crime_totals]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(crime_totals.index, crime_totals.values, color=colors)
    ax.set_xlabel('Total Cases (All Districts, All Years)')
    ax.set_title('Crime Type Breakdown — All India', fontweight='bold')
    ax.grid(axis='x', linestyle='--', alpha=0.4)

    for bar, val in zip(bars, crime_totals):
        ax.text(bar.get_width() + 50,
                bar.get_y() + bar.get_height() / 2,
                f'{int(val):,}', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('static/charts/crime_types.png', dpi=120, bbox_inches='tight')
    plt.close()


# Chart 4: top 10 most dangerous districts
def chart_top_districts():
    df = run_query("""
        SELECT CONCAT(district, ', ', state_ut) AS location,
               SUM(total_ipc_crimes) AS total
        FROM crimes
        GROUP BY district, state_ut
        ORDER BY total DESC
        LIMIT 10
    """)

    colors = plt.cm.Reds(np.linspace(0.4, 0.9, len(df)))[::-1]
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(df['location'], df['total'], color=colors)
    ax.invert_yaxis()
    ax.set_xlabel('Total IPC Crimes')
    ax.set_title('Top 10 Most Dangerous Districts', fontweight='bold')
    ax.grid(axis='x', linestyle='--', alpha=0.4)

    for bar, val in zip(bars, df['total']):
        ax.text(bar.get_width() + 100,
                bar.get_y() + bar.get_height() / 2,
                f'{int(val):,}', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig('static/charts/top_districts.png', dpi=120, bbox_inches='tight')
    plt.close()


# Chart 5: murder, rape, kidnapping comparison by state
def chart_murder_rape_by_state():
    df = run_query("""
        SELECT state_ut,
               SUM(murder)     AS Murder,
               SUM(rape)       AS Rape,
               SUM(kidnapping) AS Kidnapping
        FROM crimes
        GROUP BY state_ut
        ORDER BY Murder DESC
        LIMIT 10
    """)

    x     = np.arange(len(df))
    width = 0.28

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(x - width, df['Murder'],     width, label='Murder',     color=RED)
    ax.bar(x,         df['Rape'],       width, label='Rape',       color=ORANGE)
    ax.bar(x + width, df['Kidnapping'], width, label='Kidnapping', color=PURPLE)

    ax.set_xlabel('State/UT')
    ax.set_ylabel('Number of Cases')
    ax.set_title('Murder, Rape & Kidnapping by State — Top 10', fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(df['state_ut'], rotation=30, ha='right', fontsize=9)
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.4)

    plt.tight_layout()
    plt.savefig('static/charts/murder_rape.png', dpi=120, bbox_inches='tight')
    plt.close()


# Chart 6: dowry deaths by state
def chart_dowry_deaths():
    df = run_query("""
        SELECT state_ut, SUM(dowry_deaths) AS total
        FROM crimes
        GROUP BY state_ut
        ORDER BY total DESC
        LIMIT 12
    """)

    fig, ax = plt.subplots(figsize=(10, 5))
    colors = plt.cm.Oranges(np.linspace(0.4, 0.9, len(df)))[::-1]
    ax.bar(df['state_ut'], df['total'], color=colors)
    ax.set_xlabel('State/UT')
    ax.set_ylabel('Dowry Death Cases')
    ax.set_title('Dowry Deaths by State/UT', fontweight='bold')
    
    ax.set_xticks(range(len(df['state_ut'])))
    ax.set_xticklabels(df['state_ut'], rotation=40, ha='right', fontsize=9)
    ax.grid(axis='y', linestyle='--', alpha=0.4)

    plt.tight_layout()
    plt.savefig('static/charts/dowry_deaths.png', dpi=120, bbox_inches='tight')
    plt.close()


def generate_all_charts():
    print("Generating charts...")
    chart_crimes_by_state()
    chart_trend_by_year()
    chart_crime_type_breakdown()
    chart_top_districts()
    chart_murder_rape_by_state()
    chart_dowry_deaths()
    print("All 6 charts saved to static/charts/")


if __name__ == '__main__':
    generate_all_charts()