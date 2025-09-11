# TargetFound.msg
# Simple message for ArUco target detection events

# Header with timestamp
Header header

# Target identification
int32 target_id              # ArUco marker ID
string target_type           # Type of target (e.g., "aruco", "qr", "landmark")