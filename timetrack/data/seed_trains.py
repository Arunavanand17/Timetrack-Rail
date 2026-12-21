"""
Single source of truth for TimeTrack Rail's scheduled sample timetable catalog.
All entries represent SCHEDULED timetable reference data (not live GPS/availability).
Includes all 20 original Round 3 trains plus return-direction services across major corridors.
"""

SEED_TRAINS = [
    # 1. Pune Jn (PUNE) <-> Mumbai CSMT (CSMT)
    {
        "train_number": "11010", "train_name": "Sinhagad Express", "train_type": "Express",
        "source_code": "PUNE", "source_name": "Pune Jn",
        "dest_code": "CSMT", "dest_name": "Mumbai CSMT",
        "dep_time": "06:05", "arr_time": "09:55", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "Starts", "dep": "06:05", "day": 1},
            {"code": "SVJR", "station": "Shivajinagar (SVJR)", "arr": "06:11", "dep": "06:13", "day": 1},
            {"code": "PMP", "station": "Pimpri (PMP)", "arr": "06:23", "dep": "06:25", "day": 1},
            {"code": "CCH", "station": "Chinchwad (CCH)", "arr": "06:29", "dep": "06:30", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "07:08", "dep": "07:10", "day": 1},
            {"code": "KJT", "station": "Karjat (KJT)", "arr": "07:58", "dep": "08:00", "day": 1},
            {"code": "KYN", "station": "Kalyan Jn (KYN)", "arr": "08:42", "dep": "08:45", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "09:30", "dep": "09:33", "day": 1},
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "09:55", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12124", "train_name": "Deccan Queen SF Express", "train_type": "Superfast",
        "source_code": "PUNE", "source_name": "Pune Jn",
        "dest_code": "CSMT", "dest_name": "Mumbai CSMT",
        "dep_time": "07:15", "arr_time": "10:25", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "Starts", "dep": "07:15", "day": 1},
            {"code": "SVJR", "station": "Shivajinagar (SVJR)", "arr": "07:20", "dep": "07:22", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "08:13", "dep": "08:15", "day": 1},
            {"code": "KJT", "station": "Karjat (KJT)", "arr": "08:58", "dep": "09:00", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "10:02", "dep": "10:05", "day": 1},
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "10:25", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "11008", "train_name": "Deccan Express", "train_type": "Express",
        "source_code": "PUNE", "source_name": "Pune Jn",
        "dest_code": "CSMT", "dest_name": "Mumbai CSMT",
        "dep_time": "15:15", "arr_time": "19:05", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "Starts", "dep": "15:15", "day": 1},
            {"code": "KK", "station": "Khadki (KK)", "arr": "15:23", "dep": "15:25", "day": 1},
            {"code": "TGN", "station": "Talegaon (TGN)", "arr": "15:48", "dep": "15:50", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "16:18", "dep": "16:20", "day": 1},
            {"code": "KYN", "station": "Kalyan Jn (KYN)", "arr": "17:52", "dep": "17:55", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "18:40", "dep": "18:43", "day": 1},
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "19:05", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12128", "train_name": "Pune - Mumbai Intercity SF", "train_type": "Superfast",
        "source_code": "PUNE", "source_name": "Pune Jn",
        "dest_code": "CSMT", "dest_name": "Mumbai CSMT",
        "dep_time": "17:55", "arr_time": "21:05", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "Starts", "dep": "17:55", "day": 1},
            {"code": "SVJR", "station": "Shivajinagar (SVJR)", "arr": "18:02", "dep": "18:04", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "18:53", "dep": "18:55", "day": 1},
            {"code": "TNA", "station": "Thane (TNA)", "arr": "20:18", "dep": "20:20", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "20:42", "dep": "20:45", "day": 1},
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "21:05", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12127", "train_name": "Mumbai - Pune Intercity SF", "train_type": "Superfast",
        "source_code": "CSMT", "source_name": "Mumbai CSMT",
        "dest_code": "PUNE", "dest_name": "Pune Jn",
        "dep_time": "06:40", "arr_time": "09:57", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "Starts", "dep": "06:40", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "06:50", "dep": "06:52", "day": 1},
            {"code": "TNA", "station": "Thane (TNA)", "arr": "07:13", "dep": "07:15", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "08:53", "dep": "08:55", "day": 1},
            {"code": "SVJR", "station": "Shivajinagar (SVJR)", "arr": "09:38", "dep": "09:40", "day": 1},
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "09:57", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12123", "train_name": "Deccan Queen SF Express (Up)", "train_type": "Superfast",
        "source_code": "CSMT", "source_name": "Mumbai CSMT",
        "dest_code": "PUNE", "dest_name": "Pune Jn",
        "dep_time": "17:10", "arr_time": "20:25", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 192, "classes": ["CC", "2S"],
        "stops": [
            {"code": "CSMT", "station": "Mumbai CSMT (CSMT)", "arr": "Starts", "dep": "17:10", "day": 1},
            {"code": "DR", "station": "Dadar Central (DR)", "arr": "17:20", "dep": "17:22", "day": 1},
            {"code": "KJT", "station": "Karjat (KJT)", "arr": "18:30", "dep": "18:32", "day": 1},
            {"code": "LNL", "station": "Lonavala (LNL)", "arr": "19:16", "dep": "19:18", "day": 1},
            {"code": "SVJR", "station": "Shivajinagar (SVJR)", "arr": "20:10", "dep": "20:12", "day": 1},
            {"code": "PUNE", "station": "Pune Jn (PUNE)", "arr": "20:25", "dep": "Ends", "day": 1}
        ]
    },
    # 2. New Delhi (NDLS) <-> Kanpur Central (CNB)
    {
        "train_number": "22436", "train_name": "Varanasi Vande Bharat Exp", "train_type": "Vande Bharat",
        "source_code": "NDLS", "source_name": "New Delhi",
        "dest_code": "CNB", "dest_name": "Kanpur Central",
        "dep_time": "06:00", "arr_time": "10:08", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 440, "classes": ["CC", "EC"],
        "stops": [
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "Starts", "dep": "06:00", "day": 1},
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "10:08", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "22435", "train_name": "New Delhi Vande Bharat Exp", "train_type": "Vande Bharat",
        "source_code": "CNB", "source_name": "Kanpur Central",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "18:50", "arr_time": "23:00", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 440, "classes": ["CC", "EC"],
        "stops": [
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "Starts", "dep": "18:50", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "23:00", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12004", "train_name": "Lucknow Swarna Shatabdi", "train_type": "Shatabdi",
        "source_code": "NDLS", "source_name": "New Delhi",
        "dest_code": "CNB", "dest_name": "Kanpur Central",
        "dep_time": "06:10", "arr_time": "11:20", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 440, "classes": ["CC", "EC"],
        "stops": [
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "Starts", "dep": "06:10", "day": 1},
            {"code": "GZB", "station": "Ghaziabad (GZB)", "arr": "06:38", "dep": "06:40", "day": 1},
            {"code": "ALJN", "station": "Aligarh Jn (ALJN)", "arr": "07:50", "dep": "07:52", "day": 1},
            {"code": "TDL", "station": "Tundla Jn (TDL)", "arr": "08:50", "dep": "08:52", "day": 1},
            {"code": "ETW", "station": "Etawah Jn (ETW)", "arr": "09:48", "dep": "09:50", "day": 1},
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "11:20", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12003", "train_name": "New Delhi Swarna Shatabdi", "train_type": "Shatabdi",
        "source_code": "CNB", "source_name": "Kanpur Central",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "16:40", "arr_time": "22:25", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 440, "classes": ["CC", "EC"],
        "stops": [
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "Starts", "dep": "16:40", "day": 1},
            {"code": "ETW", "station": "Etawah Jn (ETW)", "arr": "18:08", "dep": "18:10", "day": 1},
            {"code": "TDL", "station": "Tundla Jn (TDL)", "arr": "19:15", "dep": "19:17", "day": 1},
            {"code": "ALJN", "station": "Aligarh Jn (ALJN)", "arr": "20:18", "dep": "20:20", "day": 1},
            {"code": "GZB", "station": "Ghaziabad (GZB)", "arr": "21:43", "dep": "21:45", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "22:25", "dep": "Ends", "day": 1}
        ]
    },
    # 3. KSR Bengaluru (SBC) <-> MGR Chennai Central (MAS)
    {
        "train_number": "12008", "train_name": "MGR Chennai Central Shatabdi", "train_type": "Shatabdi",
        "source_code": "SBC", "source_name": "KSR Bengaluru",
        "dest_code": "MAS", "dest_name": "MGR Chennai Central",
        "dep_time": "06:00", "arr_time": "11:00", "days": "Mon,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 362, "classes": ["CC", "EC"],
        "stops": [
            {"code": "SBC", "station": "KSR Bengaluru (SBC)", "arr": "Starts", "dep": "06:00", "day": 1},
            {"code": "KPD", "station": "Katpadi Jn (KPD)", "arr": "09:08", "dep": "09:10", "day": 1},
            {"code": "MAS", "station": "MGR Chennai Central (MAS)", "arr": "11:00", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12007", "train_name": "Mysuru Shatabdi Express", "train_type": "Shatabdi",
        "source_code": "MAS", "source_name": "MGR Chennai Central",
        "dest_code": "SBC", "dest_name": "KSR Bengaluru",
        "dep_time": "06:00", "arr_time": "10:45", "days": "Mon,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 362, "classes": ["CC", "EC"],
        "stops": [
            {"code": "MAS", "station": "MGR Chennai Central (MAS)", "arr": "Starts", "dep": "06:00", "day": 1},
            {"code": "KPD", "station": "Katpadi Jn (KPD)", "arr": "07:38", "dep": "07:40", "day": 1},
            {"code": "SBC", "station": "KSR Bengaluru (SBC)", "arr": "10:45", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12608", "train_name": "Lalbagh SF Express", "train_type": "Superfast",
        "source_code": "SBC", "source_name": "KSR Bengaluru",
        "dest_code": "MAS", "dest_name": "MGR Chennai Central",
        "dep_time": "06:25", "arr_time": "12:15", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 362, "classes": ["CC", "2S"],
        "stops": [
            {"code": "SBC", "station": "KSR Bengaluru (SBC)", "arr": "Starts", "dep": "06:25", "day": 1},
            {"code": "BWT", "station": "Bangarapet (BWT)", "arr": "07:28", "dep": "07:30", "day": 1},
            {"code": "KPD", "station": "Katpadi Jn (KPD)", "arr": "09:48", "dep": "09:50", "day": 1},
            {"code": "AJJ", "station": "Arakkonam Jn (AJJ)", "arr": "10:48", "dep": "10:50", "day": 1},
            {"code": "MAS", "station": "MGR Chennai Central (MAS)", "arr": "12:15", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12607", "train_name": "Lalbagh SF Express (Return)", "train_type": "Superfast",
        "source_code": "MAS", "source_name": "MGR Chennai Central",
        "dest_code": "SBC", "dest_name": "KSR Bengaluru",
        "dep_time": "15:30", "arr_time": "21:35", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 362, "classes": ["CC", "2S"],
        "stops": [
            {"code": "MAS", "station": "MGR Chennai Central (MAS)", "arr": "Starts", "dep": "15:30", "day": 1},
            {"code": "AJJ", "station": "Arakkonam Jn (AJJ)", "arr": "16:28", "dep": "16:30", "day": 1},
            {"code": "KPD", "station": "Katpadi Jn (KPD)", "arr": "17:23", "dep": "17:25", "day": 1},
            {"code": "BWT", "station": "Bangarapet (BWT)", "arr": "19:53", "dep": "19:55", "day": 1},
            {"code": "SBC", "station": "KSR Bengaluru (SBC)", "arr": "21:35", "dep": "Ends", "day": 1}
        ]
    },
    # 4. Patna Jn (PNBE) <-> New Delhi (NDLS)
    {
        "train_number": "12309", "train_name": "Rajendra Nagar Rajdhani Exp", "train_type": "Rajdhani",
        "source_code": "PNBE", "source_name": "Patna Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "19:35", "arr_time": "07:40", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 1001, "classes": ["1A", "2A", "3A"],
        "stops": [
            {"code": "PNBE", "station": "Patna Jn (PNBE)", "arr": "Starts", "dep": "19:35", "day": 1},
            {"code": "DDU", "station": "Pt DD Upadhyaya Jn (DDU)", "arr": "22:12", "dep": "22:22", "day": 1},
            {"code": "PRYJ", "station": "Prayagraj Jn (PRYJ)", "arr": "00:10", "dep": "00:12", "day": 2},
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "02:15", "dep": "02:20", "day": 2},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "07:40", "dep": "Ends", "day": 2}
        ]
    },
    {
        "train_number": "12310", "train_name": "New Delhi - Patna Tejas Rajdhani", "train_type": "Rajdhani",
        "source_code": "NDLS", "source_name": "New Delhi",
        "dest_code": "PNBE", "dest_name": "Patna Jn",
        "dep_time": "17:10", "arr_time": "04:40", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 1001, "classes": ["1A", "2A", "3A"],
        "stops": [
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "Starts", "dep": "17:10", "day": 1},
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "21:52", "dep": "21:57", "day": 1},
            {"code": "PRYJ", "station": "Prayagraj Jn (PRYJ)", "arr": "23:55", "dep": "23:57", "day": 1},
            {"code": "DDU", "station": "Pt DD Upadhyaya Jn (DDU)", "arr": "01:55", "dep": "02:05", "day": 2},
            {"code": "PNBE", "station": "Patna Jn (PNBE)", "arr": "04:40", "dep": "Ends", "day": 2}
        ]
    },
    {
        "train_number": "12393", "train_name": "Sampoorna Kranti SF Exp", "train_type": "Superfast",
        "source_code": "PNBE", "source_name": "Patna Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "19:25", "arr_time": "07:55", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 1001, "classes": ["1A", "2A", "3A", "SL"],
        "stops": [
            {"code": "PNBE", "station": "Patna Jn (PNBE)", "arr": "Starts", "dep": "19:25", "day": 1},
            {"code": "ARA", "station": "Ara Jn (ARA)", "arr": "20:02", "dep": "20:04", "day": 1},
            {"code": "DDU", "station": "Pt DD Upadhyaya Jn (DDU)", "arr": "22:22", "dep": "22:32", "day": 1},
            {"code": "CNB", "station": "Kanpur Central (CNB)", "arr": "02:30", "dep": "02:35", "day": 2},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "07:55", "dep": "Ends", "day": 2}
        ]
    },
    # 5. Howrah Jn (HWH) <-> Bhubaneswar (BBS)
    {
        "train_number": "22895", "train_name": "Howrah - Puri Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "HWH", "source_name": "Howrah Jn",
        "dest_code": "BBS", "dest_name": "Bhubaneswar",
        "dep_time": "06:10", "arr_time": "11:10", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 438, "classes": ["CC", "EC"],
        "stops": [
            {"code": "HWH", "station": "Howrah Jn (HWH)", "arr": "Starts", "dep": "06:10", "day": 1},
            {"code": "KGP", "station": "Kharagpur Jn (KGP)", "arr": "07:38", "dep": "07:40", "day": 1},
            {"code": "BLS", "station": "Balasore (BLS)", "arr": "08:50", "dep": "08:52", "day": 1},
            {"code": "CTC", "station": "Cuttack Jn (CTC)", "arr": "10:35", "dep": "10:37", "day": 1},
            {"code": "BBS", "station": "Bhubaneswar (BBS)", "arr": "11:10", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "22896", "train_name": "Puri - Howrah Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "BBS", "source_name": "Bhubaneswar",
        "dest_code": "HWH", "dest_name": "Howrah Jn",
        "dep_time": "15:10", "arr_time": "20:30", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 438, "classes": ["CC", "EC"],
        "stops": [
            {"code": "BBS", "station": "Bhubaneswar (BBS)", "arr": "Starts", "dep": "15:10", "day": 1},
            {"code": "CTC", "station": "Cuttack Jn (CTC)", "arr": "15:36", "dep": "15:38", "day": 1},
            {"code": "BLS", "station": "Balasore (BLS)", "arr": "17:20", "dep": "17:22", "day": 1},
            {"code": "KGP", "station": "Kharagpur Jn (KGP)", "arr": "18:48", "dep": "18:50", "day": 1},
            {"code": "HWH", "station": "Howrah Jn (HWH)", "arr": "20:30", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12073", "train_name": "Howrah - Bhubaneswar Jan Shatabdi", "train_type": "Jan Shatabdi",
        "source_code": "HWH", "source_name": "Howrah Jn",
        "dest_code": "BBS", "dest_name": "Bhubaneswar",
        "dep_time": "13:25", "arr_time": "20:05", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 438, "classes": ["CC", "2S"],
        "stops": [
            {"code": "HWH", "station": "Howrah Jn (HWH)", "arr": "Starts", "dep": "13:25", "day": 1},
            {"code": "KGP", "station": "Kharagpur Jn (KGP)", "arr": "15:05", "dep": "15:10", "day": 1},
            {"code": "CTC", "station": "Cuttack Jn (CTC)", "arr": "19:15", "dep": "19:20", "day": 1},
            {"code": "BBS", "station": "Bhubaneswar (BBS)", "arr": "20:05", "dep": "Ends", "day": 1}
        ]
    },
    # 6. Ahmedabad Jn (ADI) <-> Mumbai Central (MMCT)
    {
        "train_number": "20902", "train_name": "Gandhinagar - Mumbai Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "ADI", "source_name": "Ahmedabad Jn",
        "dest_code": "MMCT", "dest_name": "Mumbai Central",
        "dep_time": "14:40", "arr_time": "20:15", "days": "Mon,Tue,Thu,Fri,Sat,Sun",
        "distance_km": 491, "classes": ["CC", "EC"],
        "stops": [
            {"code": "ADI", "station": "Ahmedabad Jn (ADI)", "arr": "Starts", "dep": "14:40", "day": 1},
            {"code": "BRC", "station": "Vadodara Jn (BRC)", "arr": "15:46", "dep": "15:51", "day": 1},
            {"code": "ST", "station": "Surat (ST)", "arr": "17:13", "dep": "17:18", "day": 1},
            {"code": "BVI", "station": "Borivali (BVI)", "arr": "19:33", "dep": "19:36", "day": 1},
            {"code": "MMCT", "station": "Mumbai Central (MMCT)", "arr": "20:15", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "20901", "train_name": "Mumbai - Gandhinagar Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "MMCT", "source_name": "Mumbai Central",
        "dest_code": "ADI", "dest_name": "Ahmedabad Jn",
        "dep_time": "06:00", "arr_time": "11:25", "days": "Mon,Tue,Thu,Fri,Sat,Sun",
        "distance_km": 491, "classes": ["CC", "EC"],
        "stops": [
            {"code": "MMCT", "station": "Mumbai Central (MMCT)", "arr": "Starts", "dep": "06:00", "day": 1},
            {"code": "BVI", "station": "Borivali (BVI)", "arr": "06:22", "dep": "06:25", "day": 1},
            {"code": "ST", "station": "Surat (ST)", "arr": "08:53", "dep": "08:58", "day": 1},
            {"code": "BRC", "station": "Vadodara Jn (BRC)", "arr": "10:15", "dep": "10:20", "day": 1},
            {"code": "ADI", "station": "Ahmedabad Jn (ADI)", "arr": "11:25", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12010", "train_name": "Ahmedabad - Mumbai Shatabdi", "train_type": "Shatabdi",
        "source_code": "ADI", "source_name": "Ahmedabad Jn",
        "dest_code": "MMCT", "dest_name": "Mumbai Central",
        "dep_time": "15:10", "arr_time": "21:35", "days": "Mon,Tue,Wed,Thu,Fri,Sat",
        "distance_km": 491, "classes": ["CC", "EC"],
        "stops": [
            {"code": "ADI", "station": "Ahmedabad Jn (ADI)", "arr": "Starts", "dep": "15:10", "day": 1},
            {"code": "BRC", "station": "Vadodara Jn (BRC)", "arr": "16:28", "dep": "16:33", "day": 1},
            {"code": "ST", "station": "Surat (ST)", "arr": "18:05", "dep": "18:10", "day": 1},
            {"code": "MMCT", "station": "Mumbai Central (MMCT)", "arr": "21:35", "dep": "Ends", "day": 1}
        ]
    },
    # 7. Jaipur Jn (JP) <-> New Delhi (NDLS)
    {
        "train_number": "12016", "train_name": "Ajmer - New Delhi Shatabdi", "train_type": "Shatabdi",
        "source_code": "JP", "source_name": "Jaipur Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "17:50", "arr_time": "22:40", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 308, "classes": ["CC", "EC"],
        "stops": [
            {"code": "JP", "station": "Jaipur Jn (JP)", "arr": "Starts", "dep": "17:50", "day": 1},
            {"code": "AWR", "station": "Alwar Jn (AWR)", "arr": "19:42", "dep": "19:45", "day": 1},
            {"code": "GGN", "station": "Gurgaon (GGN)", "arr": "21:43", "dep": "21:45", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "22:40", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12015", "train_name": "New Delhi - Ajmer Shatabdi", "train_type": "Shatabdi",
        "source_code": "NDLS", "source_name": "New Delhi",
        "dest_code": "JP", "dest_name": "Jaipur Jn",
        "dep_time": "06:10", "arr_time": "10:40", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 308, "classes": ["CC", "EC"],
        "stops": [
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "Starts", "dep": "06:10", "day": 1},
            {"code": "GGN", "station": "Gurgaon (GGN)", "arr": "06:48", "dep": "06:50", "day": 1},
            {"code": "AWR", "station": "Alwar Jn (AWR)", "arr": "08:30", "dep": "08:33", "day": 1},
            {"code": "JP", "station": "Jaipur Jn (JP)", "arr": "10:40", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12985", "train_name": "Jaipur - Delhi Double Decker", "train_type": "Double Decker",
        "source_code": "JP", "source_name": "Jaipur Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "06:00", "arr_time": "10:30", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 308, "classes": ["CC", "EC"],
        "stops": [
            {"code": "JP", "station": "Jaipur Jn (JP)", "arr": "Starts", "dep": "06:00", "day": 1},
            {"code": "AWR", "station": "Alwar Jn (AWR)", "arr": "07:53", "dep": "07:55", "day": 1},
            {"code": "GGN", "station": "Gurgaon (GGN)", "arr": "09:44", "dep": "09:46", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "10:30", "dep": "Ends", "day": 1}
        ]
    },
    # 8. Secunderabad Jn (SC) <-> Vijayawada Jn (BZA)
    {
        "train_number": "20707", "train_name": "Secunderabad - Visakhapatnam Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "SC", "source_name": "Secunderabad Jn",
        "dest_code": "BZA", "dest_name": "Vijayawada Jn",
        "dep_time": "05:05", "arr_time": "08:50", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 351, "classes": ["CC", "EC"],
        "stops": [
            {"code": "SC", "station": "Secunderabad Jn (SC)", "arr": "Starts", "dep": "05:05", "day": 1},
            {"code": "WL", "station": "Warangal (WL)", "arr": "06:33", "dep": "06:35", "day": 1},
            {"code": "KMT", "station": "Khammam (KMT)", "arr": "07:38", "dep": "07:40", "day": 1},
            {"code": "BZA", "station": "Vijayawada Jn (BZA)", "arr": "08:50", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "20708", "train_name": "Visakhapatnam - Secunderabad Vande Bharat", "train_type": "Vande Bharat",
        "source_code": "BZA", "source_name": "Vijayawada Jn",
        "dest_code": "SC", "dest_name": "Secunderabad Jn",
        "dep_time": "10:05", "arr_time": "14:15", "days": "Mon,Tue,Wed,Fri,Sat,Sun",
        "distance_km": 351, "classes": ["CC", "EC"],
        "stops": [
            {"code": "BZA", "station": "Vijayawada Jn (BZA)", "arr": "Starts", "dep": "10:05", "day": 1},
            {"code": "KMT", "station": "Khammam (KMT)", "arr": "11:18", "dep": "11:20", "day": 1},
            {"code": "WL", "station": "Warangal (WL)", "arr": "12:23", "dep": "12:25", "day": 1},
            {"code": "SC", "station": "Secunderabad Jn (SC)", "arr": "14:15", "dep": "Ends", "day": 1}
        ]
    },
    # 9. Kota Jn (KOTA) <-> New Delhi (NDLS) - JEE/NEET Aspirant Corridor
    {
        "train_number": "12059", "train_name": "Kota - Hazrat Nizamuddin Jan Shatabdi", "train_type": "Jan Shatabdi",
        "source_code": "KOTA", "source_name": "Kota Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "05:55", "arr_time": "12:30", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 465, "classes": ["CC", "2S"],
        "stops": [
            {"code": "KOTA", "station": "Kota Jn (KOTA)", "arr": "Starts", "dep": "05:55", "day": 1},
            {"code": "SWM", "station": "Sawai Madhopur (SWM)", "arr": "07:03", "dep": "07:05", "day": 1},
            {"code": "MTJ", "station": "Mathura Jn (MTJ)", "arr": "10:15", "dep": "10:17", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "12:30", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12951", "train_name": "Mumbai - New Delhi Tejas Rajdhani", "train_type": "Rajdhani",
        "source_code": "KOTA", "source_name": "Kota Jn",
        "dest_code": "NDLS", "dest_name": "New Delhi",
        "dep_time": "03:20", "arr_time": "08:32", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 465, "classes": ["1A", "2A", "3A"],
        "stops": [
            {"code": "KOTA", "station": "Kota Jn (KOTA)", "arr": "03:15", "dep": "03:20", "day": 1},
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "08:32", "dep": "Ends", "day": 1}
        ]
    },
    {
        "train_number": "12952", "train_name": "New Delhi - Mumbai Tejas Rajdhani", "train_type": "Rajdhani",
        "source_code": "NDLS", "source_name": "New Delhi",
        "dest_code": "KOTA", "dest_name": "Kota Jn",
        "dep_time": "16:55", "arr_time": "21:35", "days": "Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        "distance_km": 465, "classes": ["1A", "2A", "3A"],
        "stops": [
            {"code": "NDLS", "station": "New Delhi (NDLS)", "arr": "Starts", "dep": "16:55", "day": 1},
            {"code": "KOTA", "station": "Kota Jn (KOTA)", "arr": "21:35", "dep": "Ends", "day": 1}
        ]
    },
]
