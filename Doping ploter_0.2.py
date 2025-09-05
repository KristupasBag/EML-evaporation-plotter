import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.widgets import SpanSelector
from tkinter import Tk
from tkinter.filedialog import askopenfilename

# -------------------------
# FILE SELECTION USING TKINTER
# -------------------------
root = Tk()
root.withdraw()  # Hide the main Tkinter window
file_path = askopenfilename(
    title="Select CSV file",
    filetypes=[("All Files", "*.*")]
)
root.destroy()  # Close Tkinter root

if not file_path:
    raise ValueError("No file selected!")

# -------------------------
# CONFIGURATION
# -------------------------
rate_multiplier = 4  # Adjustable multiplier for rate and layer thickness

# -------------------------
# READ CSV
# -------------------------
df = pd.read_csv(file_path)

# Clean column names
df.columns = df.columns.str.strip()

# Drop DATE and TIME columns if they exist
for col in ["DATE", "TIME"]:
    if col in df.columns:
        df = df.drop(columns=[col])

# Insert Time column as index
df.insert(0, "Time", range(len(df)))

# Remove "Cluster1." prefix from column names
df.columns = [col.replace("Cluster1.", "") for col in df.columns]

# Identify rate and thickness columns
rate_cols = [col for col in df.columns if "Rate" in col]
thickness_cols = [col for col in df.columns if "Thickness" in col]

if len(rate_cols) < 2 or len(thickness_cols) < 2:
    raise ValueError("The dataset must contain at least 2 Rate and 2 Thickness columns.")

# -------------------------
# CREATE LAYER THICKNESS AND DOPING COLUMNS
# -------------------------
# Layer thickness in nm for Doping calculation
df["Layer_Thickness"] = (df[thickness_cols[0]] / rate_multiplier + df[thickness_cols[1]])*100
print(df["Layer_Thickness"])
# Updated Doping formula
df["Doping"] = (df[rate_cols[0]] / rate_multiplier) / (df[rate_cols[1]] + df[rate_cols[0]] / rate_multiplier)

# Convert Thickness1 & Thickness2 to nm for plotting
for col in thickness_cols:
    df[col + "_nm"] = df[col]

# -------------------------
# INITIAL PLOT WITH SPAN SELECTOR
# -------------------------
fig, ax1 = plt.subplots(figsize=(14, 8))

# Plot Rates
for col in rate_cols:
    ax1.step(df["Time"], df[col], label=fr'${col}$')
ax1.set_xlabel(r'$\text{Time, s}$', fontsize=14)
ax1.set_ylabel(r'$\text{Rate, Å/s}$', fontsize=14)
ax1.set_ylim(bottom=0)
ax1.grid(True)

# Twin y-axis for Thickness1 & Thickness2 in nm
ax2 = ax1.twinx()
for col in thickness_cols:
    ax2.plot(df["Time"], df[col + "_nm"], linestyle='--', label=fr'${col}$')
ax2.set_ylabel(r'$\text{Thickness, kÅ}$', fontsize=14)
ax2.set_ylim(bottom=0)

# Combine legends
lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax2.get_legend_handles_labels()
ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='best')

plt.title(r'$\text{Select a Time Range with the Mouse}$', fontsize=16)

# -------------------------
# SPAN SELECTION HANDLER
# -------------------------
def onselect(xmin, xmax):
    global df, fig

    # Close the initial figure
    plt.close(fig)

    # Filter data in selected range
    df_filtered = df[(df["Time"] >= xmin) & (df["Time"] <= xmax)].copy()
    df_filtered["Time"] = df_filtered["Time"] - df_filtered["Time"].iloc[0]

    # Recalculate Layer_Thickness (nm) and Doping
    df_filtered["Layer_Thickness"] = (
        df_filtered[thickness_cols[0]] / rate_multiplier + df_filtered[thickness_cols[1]]
    )
    df_filtered["Doping"] = (df_filtered[rate_cols[0]] / rate_multiplier) / (
        df_filtered[rate_cols[1]] + df_filtered[rate_cols[0]] / rate_multiplier
    )

    # Convert Thickness1 & Thickness2 to kÅ
    for col in thickness_cols:
        df_filtered[col + "_kÅ"] = df_filtered[col]

    # -------------------------
    # CREATE TWO SUBPLOTS
    # -------------------------
    fig2, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(16, 6))

    # LEFT SUBPLOT: Rates and Thicknesses vs Time
    for col in rate_cols:
        ax_left.step(df_filtered["Time"], df_filtered[col], label=fr'${col}$')
    ax_left.set_xlabel(r'$\text{Time, s}$', fontsize=14)
    ax_left.set_ylabel(r'$\text{Rate, Å/s}$', fontsize=14)
    ax_left.set_ylim(bottom=0)
    ax_left.grid(True)

    ax_left2 = ax_left.twinx()
    for col in thickness_cols:
        ax_left2.plot(df_filtered["Time"], df_filtered[col + "_kÅ"], linestyle='--', linewidth=2,
                      label=fr'${col}$')
    ax_left2.set_ylabel(r'$\text{Thickness, kÅ}$', fontsize=14)
    ax_left2.set_ylim(bottom=0)

    # Combine legends for left plot
    lines_l1, labels_l1 = ax_left.get_legend_handles_labels()
    lines_l2, labels_l2 = ax_left2.get_legend_handles_labels()
    ax_left.legend(lines_l1 + lines_l2, labels_l1 + labels_l2, loc='best')
    ax_left.set_title(r'$\text{Rates and Thickness vs Time}$', fontsize=14)

    # RIGHT SUBPLOT: Average Doping vs Layer_Thickness (nm)
    avg_doping = df_filtered.groupby("Layer_Thickness")["Doping"].mean().reset_index()
    ax_right.step(avg_doping["Layer_Thickness"]*100, avg_doping["Doping"]*100, where='post', color="green", linewidth=2.2,
                  label=r'$\text{Doping}$')

    # Overall average Doping
    overall_avg = df_filtered["Doping"].mean()
    ax_right.axhline(overall_avg*100, color="red", linestyle='--', linewidth=1.8,
                     label=fr'$\text{{Average Doping}}={(overall_avg*100):.1f}$%')

    ax_right.set_xlabel(r'$\text{Layer Thickness, nm}$', fontsize=14)
    ax_right.set_ylabel(r'$\text{Doping, %}$', fontsize=14)
    ax_right.set_ylim(bottom=0)
    ax_right.grid(True)
    ax_right.legend(loc='best')
    ax_right.set_title(r'$\text{Average Doping vs Layer Thickness}$', fontsize=14)
    ax_right.set_xlim(avg_doping["Layer_Thickness"].min(), avg_doping["Layer_Thickness"].max()*100)

    plt.tight_layout()
    plt.show()

# -------------------------
# ACTIVATE SPAN SELECTOR
# -------------------------
span = SpanSelector(
    ax1,
    onselect,
    "horizontal",
    useblit=True,
    props=dict(alpha=0.3, facecolor="red")
)

plt.tight_layout()
plt.show()
