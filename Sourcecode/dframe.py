import pandas as pd
from pathlib import Path
import random
import os

# Path to database folder
path = Path("database")
path.mkdir(exist_ok=True)

# --------------------------
# CSV Setup
# --------------------------
def init_voter_csv():
    file = path / 'voterList.csv'
    if not file.exists():
        df = pd.DataFrame(columns=['voter_id','Name','Gender','Zone','City','DOB','Passw','AdmissionNo','Email','hasVoted','isVerified'])
        df.to_csv(file, index=False)

def init_cand_csv():
    file = path / 'cand_list.csv'
    if not file.exists():
        df = pd.DataFrame(columns=['Sign','Name','Vote Count','Photo','Policy','Age','Gender'])
        sample_candidates = [
            ['BJP', 'Narendra Modi', 0, 'modi.jpg', 'Development and National Security', '72', 'Male'],
            ['INC', 'Rahul Gandhi', 0, 'rahul.jpg', 'Youth Empowerment and Education', '53', 'Male'],
            ['AAP', 'Arvind Kejriwal', 0, 'kejriwal.jpg', 'Healthcare and Education Reform', '55', 'Male'],
            ['BSP', 'Mayawati', 0, 'mayawati.jpg', 'Social Justice and Equality', '67', 'Female']
        ]
        for cand in sample_candidates:
            df.loc[len(df)] = cand
        df.to_csv(file, index=False)

# Initialize CSV files
init_voter_csv()
init_cand_csv()

# --------------------------
# Reset Functions
# --------------------------
def count_reset():
    df_voter = pd.read_csv(path / 'voterList.csv')
    df_voter['hasVoted'] = 0
    df_voter['isVerified'] = 1  # Auto-verified
    df_voter.to_csv(path / 'voterList.csv', index=False)

    df_cand = pd.read_csv(path / 'cand_list.csv')
    df_cand['Vote Count'] = 0
    df_cand.to_csv(path / 'cand_list.csv', index=False)

# --------------------------
# Voter Verification
# --------------------------
def verify(vid, passw):
    df_voter = pd.read_csv(path / 'voterList.csv')
    if df_voter.empty: 
        return False
    df_voter['voter_id'] = df_voter['voter_id'].astype(int)
    df_voter['Passw'] = df_voter['Passw'].astype(str).str.strip()
    df_voter['isVerified'] = df_voter['isVerified'].fillna(1).astype(int)
    matched = df_voter[(df_voter['voter_id']==vid) & (df_voter['Passw']==passw.strip()) & (df_voter['isVerified']==1)]
    return not matched.empty

def isEligible(vid):
    df_voter = pd.read_csv(path / 'voterList.csv')
    if df_voter.empty:
        return False
    df_voter['voter_id'] = df_voter['voter_id'].astype(int)
    df_voter['hasVoted'] = df_voter['hasVoted'].fillna(0).astype(int)
    df_voter['isVerified'] = df_voter['isVerified'].fillna(1).astype(int)
    matched = df_voter[(df_voter['voter_id']==vid) & (df_voter['hasVoted']==0) & (df_voter['isVerified']==1)]
    return not matched.empty

# --------------------------
# Voting
# --------------------------
def vote_update(candidates, vid):
    """
    Updated to support voting for exactly 2 candidates
    Args:
        candidates: list of candidate Signs/IDs (should be exactly 2)
        vid: voter ID
    """
    df_voter = pd.read_csv(path / 'voterList.csv')
    df_cand = pd.read_csv(path / 'cand_list.csv')

    df_voter['voter_id'] = df_voter['voter_id'].astype(int)
    df_voter['hasVoted'] = df_voter['hasVoted'].fillna(0).astype(int)
    df_voter['isVerified'] = df_voter['isVerified'].fillna(1).astype(int)
    df_cand['Sign'] = df_cand['Sign'].astype(str).str.strip()

    # Check if voter is eligible
    voter = df_voter[(df_voter['voter_id']==int(vid)) & 
                     (df_voter['hasVoted']==0) & 
                     (df_voter['isVerified']==1)]
    if voter.empty:
        return False, "You are either not verified or have already voted."

    # Validate candidates list
    if not candidates or len(candidates) != 2:
        return False, "You must vote for exactly 2 candidates."

    # Increment vote count for each selected candidate
    for sign in candidates:
        sign = str(sign).strip()
        idx = df_cand.index[df_cand['Sign'].str.lower() == sign.lower()].tolist()
        
        if not idx:
            return False, f"Selected candidate '{sign}' not found."
        
        df_cand.at[idx[0], 'Vote Count'] += 1

    df_cand.to_csv(path / 'cand_list.csv', index=False)

    # Mark voter as voted
    idx_v = df_voter.index[df_voter['voter_id']==int(vid)].tolist()
    df_voter.at[idx_v[0], 'hasVoted'] = 1
    df_voter.to_csv(path / 'voterList.csv', index=False)

    return True, "Vote cast successfully for 2 candidates!"

def show_result():
    df_cand = pd.read_csv(path / 'cand_list.csv')
    return dict(zip(df_cand['Sign'], df_cand['Vote Count']))

# --------------------------
# Registration (No Email Verification)
# --------------------------
def taking_data_voter(name, gender, zone, city, dob, admission_no, email):
    df_voter = pd.read_csv(path / 'voterList.csv')

    for col in ['AdmissionNo','Email']:
        if col not in df_voter.columns:
            df_voter[col] = ''

    df_voter['AdmissionNo'] = df_voter['AdmissionNo'].astype(str).str.strip()
    df_voter['Email'] = df_voter['Email'].astype(str).str.strip()

    # Check for duplicate Admission Number first
    admission_duplicate = df_voter[df_voter['AdmissionNo'] == admission_no.strip()]
    if not admission_duplicate.empty:
        return None  # Admission number already exists

    # Check for duplicate personal info
    personal_duplicate = df_voter[
        (df_voter['Name'].str.strip().str.lower() == name.strip().lower()) &
        (df_voter['Gender'].str.strip().str.lower() == gender.strip().lower()) &
        (df_voter['Zone'].str.strip().str.lower() == zone.strip().lower()) &
        (df_voter['City'].str.strip().str.lower() == city.strip().lower()) &
        (df_voter['DOB'].str.strip() == dob.strip())
    ]
    
    if not personal_duplicate.empty:
        return None  # This person already registered

    vid = 10001 if df_voter.empty else df_voter['voter_id'].max() + 1
    
    # Password is same as Admission Number
    password = admission_no.strip()

    new_row = pd.DataFrame({
        'voter_id':[vid],
        'Name':[name],
        'Gender':[gender],
        'Zone':[zone],
        'City':[city],
        'DOB':[dob],
        'Passw':[password],  # Password = Admission Number
        'AdmissionNo':[admission_no.strip()],
        'Email':[email.strip()],
        'hasVoted':[0],
        'isVerified':[1]  # Auto-verified, no OTP needed
    })

    df_voter = pd.concat([df_voter, new_row], ignore_index=True)
    df_voter.to_csv(path / 'voterList.csv', index=False)
    
    return vid

# --------------------------
# Admin Add Person
# --------------------------
def admin_add_voter(name, gender, zone, city, dob, admission_no, email):
    """Admin function to add a new voter directly"""
    df_voter = pd.read_csv(path / 'voterList.csv')

    for col in ['AdmissionNo','Email']:
        if col not in df_voter.columns:
            df_voter[col] = ''

    df_voter['AdmissionNo'] = df_voter['AdmissionNo'].astype(str).str.strip()
    df_voter['Email'] = df_voter['Email'].astype(str).str.strip()

    # Check for duplicates
    duplicate = df_voter[df_voter['AdmissionNo'] == admission_no.strip()]
    
    if not duplicate.empty:
        return None, "Admission Number already exists"

    vid = 10001 if df_voter.empty else df_voter['voter_id'].max() + 1
    
    # Password is same as Admission Number
    password = admission_no.strip()

    new_row = pd.DataFrame({
        'voter_id':[vid],
        'Name':[name],
        'Gender':[gender],
        'Zone':[zone],
        'City':[city],
        'DOB':[dob],
        'Passw':[password],  # Password = Admission Number
        'AdmissionNo':[admission_no.strip()],
        'Email':[email.strip()],
        'hasVoted':[0],
        'isVerified':[1]  # Auto-verified
    })

    df_voter = pd.concat([df_voter, new_row], ignore_index=True)
    df_voter.to_csv(path / 'voterList.csv', index=False)
    
    return vid, f"Voter added successfully. Voter ID: {vid}, Password: {password}"

def admin_add_candidate(sign, name, photo, policy, age, gender):
    """Admin function to add a new candidate"""
    df_cand = pd.read_csv(path / 'cand_list.csv')
    
    # Check for duplicate
    if sign in df_cand['Sign'].values:
        return False, "Candidate with this symbol already exists"
    
    new_row = pd.DataFrame({
        'Sign':[sign],
        'Name':[name],
        'Vote Count':[0],
        'Photo':[photo],
        'Policy':[policy],
        'Age':[age],
        'Gender':[gender]
    })
    
    df_cand = pd.concat([df_cand, new_row], ignore_index=True)
    df_cand.to_csv(path / 'cand_list.csv', index=False)
    
    return True, "Candidate added successfully"

def get_all_voters():
    """Get all voters for admin view"""
    df_voter = pd.read_csv(path / 'voterList.csv')
    return df_voter.to_dict('records')

# --------------------------
# Utility Functions
# --------------------------
def get_voter_name(vid):
    df_voter = pd.read_csv(path / 'voterList.csv')
    voter = df_voter[df_voter['voter_id']==vid]
    return voter.iloc[0]['Name'] if not voter.empty else "User"

def get_all_candidates():
    df_cand = pd.read_csv(path / 'cand_list.csv')
    df_cand['Sign'] = df_cand['Sign'].astype(str).str.strip()
    df_cand['Name'] = df_cand['Name'].fillna('').astype(str)
    df_cand['Photo'] = df_cand['Photo'].fillna('').astype(str)
    df_cand['Policy'] = df_cand['Policy'].fillna('').astype(str)
    df_cand['Age'] = df_cand['Age'].fillna('').astype(str)
    df_cand['Gender'] = df_cand['Gender'].fillna('').astype(str)

    candidates = []
    for idx, row in df_cand.iterrows():
        candidates.append({
            'id': row['Sign'],
            'name': row['Name'],
            'class': row['Sign'],
            'symbol': row['Sign'],
            'photo': f"static/images/{row['Photo']}" if row['Photo'] and row['Photo'] != 'nan' else "https://via.placeholder.com/350x250?text=Candidate",
            'policy': row['Policy'] if row['Policy'] != 'nan' else "No policy available",
            'age': row['Age'] if row['Age'] != 'nan' else "N/A",
            'gender': row['Gender'] if row['Gender'] != 'nan' else "N/A"
        })
    return candidates