from pathlib import Path
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
ROOM_MAP={"Mathews Theatre A":"MathewsThA","Mathews Theatre B":"MathewsThB","Mathews Theatre C":"MathewsThC","Mathews Theatre D":"MathewsThD","UNSW Business School 105":"BUS 105","UNSW Business School 115":"BUS 115","Central Lecture Block 7":"CLB 7","Central Lecture Block 8":"CLB 8","Physics Theatre":"PhysicsTh"}
ROBOD_META=pd.DataFrame({"room":[f"Room {i}" for i in range(1,6)],"fungsi":["Lecture room","Lecture room","Office","Office","Library"],"kapasitas":[40,40,15,25,36]})

def load_and_prepare():
    unsw=DATA/"unsw"; robod_dir=DATA/"robod"
    required=[unsw/"2017_sem2_attendance_data.csv",unsw/"2018_sem2_attendance_data.csv"]
    if not all(p.exists() for p in required):
        raise FileNotFoundError("File attendance UNSW tidak ditemukan di data/unsw.")
    att_raw=pd.concat([pd.read_csv(p) for p in required],ignore_index=True)
    weekly_files=sorted(unsw.glob("week*_computed_data.csv"),key=lambda p:int(p.name.split("_")[0].replace("week","")))
    if not weekly_files: raise FileNotFoundError("File week*_computed_data.csv tidak ditemukan di data/unsw.")
    weekly=pd.concat([pd.read_csv(p) for p in weekly_files],ignore_index=True)
    att=att_raw.drop(columns=["Unnamed: 0"],errors="ignore").drop_duplicates().reset_index(drop=True)
    seats=weekly.groupby("RoomName")["NumSeats"].first()
    att["RoomName"]=att["room_name"].map(ROOM_MAP)
    att["NumSeats"]=att["RoomName"].map(seats)
    att=att.dropna(subset=["NumSeats"]).copy()
    att["NumSeats"]=att["NumSeats"].astype(int)
    att["seat_util"]=att["attendance"]/att["NumSeats"]*100
    att["att_rate"]=att["attendance"]/att["enrollment"]*100
    att["duration_h"]=pd.to_timedelta(att["class_duration"]).dt.total_seconds()/3600
    att["hour"]=att["start_time"].astype(str).str[:5]
    att["room_size"]=pd.cut(att["NumSeats"],bins=[0,150,300,600],labels=["Kecil (35-110)","Sedang (231-246)","Besar (369-497)"])
    att["faculty_s"]=np.where(att["faculty"].astype(str).str.contains(";"),"Lintas fakultas",att["faculty"])
    att["faculty_s"]=att["faculty_s"].replace({"Faculty of Law":"Lainnya"})
    att["degree_s"]=att["degree"].replace({"Postgraduate;Undergraduate":"Gabungan"})
    att["lecture"]=np.where(att["class_type"]=="Lecture","Lecture","Non-lecture")
    att["week13_flag"]=(att["year"]==2017)&(att["week"]==13)
    att["over_capacity"]=att["attendance"]>att["NumSeats"]
    robod_files=[robod_dir/f"combined_Room{i}.csv" for i in range(1,6)]
    if not all(p.exists() for p in robod_files): raise FileNotFoundError("Lima file combined_Room1.csv sampai combined_Room5.csv harus ada di data/robod.")
    frames=[]
    for i,p in enumerate(robod_files,1):
        f=pd.read_csv(p); f["room"]=f"Room {i}"; frames.append(f)
    robod=pd.concat(frames,ignore_index=True)
    robod["timestamp"]=pd.to_datetime(robod["timestamp"])
    robod=robod.merge(ROBOD_META,on="room",how="left")
    energy_cols=["lighting_energy","plug_load_energy","ceiling_fan_energy"]
    robod["room_energy_kwh"]=robod[energy_cols].fillna(0).sum(axis=1)
    robod["room_power_kw"]=robod["room_energy_kwh"]*12
    robod["occupied"]=robod["occupant_count"]>0
    robod["weekday"]=robod["timestamp"].dt.dayofweek<5
    robod["hour"]=robod["timestamp"].dt.hour
    robod["working_hours"]=robod["weekday"]&robod["hour"].between(8,17)
    robod["date"]=robod["timestamp"].dt.date
    return {"att":att,"weekly":weekly,"robod":robod,"att_raw":att_raw}
