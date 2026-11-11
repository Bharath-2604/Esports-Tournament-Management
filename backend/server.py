import os
import traceback
import oracledb

from datetime import datetime
from functools import wraps

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from .db import get_connection
except ImportError:
    from db import get_connection


# ==========================================
# FLASK APP AND SESSION CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY environment variable is missing.")

app.config.update(
    SESSION_COOKIE_NAME="esports_session_v1",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="None",
    SESSION_COOKIE_PARTITIONED=True,
    SESSION_COOKIE_PATH="/",
    SESSION_COOKIE_DOMAIN=None
)

CORS(
    app,
    supports_credentials=True,
    resources={
        r"/*": {
            "origins": [
                "http://127.0.0.1:5500",
                "http://localhost:5500",
                "https://esports-tournament-management.netlify.app"
            ]
        }
    }
)


# ==========================================
# COMMON HELPER FUNCTIONS
# ==========================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "player_id" not in session:
            return jsonify({"error": "Please login first."}), 401

        return function(*args, **kwargs)

    return wrapper


def close_database(cursor, connection):
    """Close cursor and connection safely."""

    if cursor:
        try:
            cursor.close()
        except Exception:
            traceback.print_exc()

    if connection:
        try:
            connection.close()
        except Exception:
            traceback.print_exc()


def get_next_id(cursor, table_name, column_name, minimum=0):
    cursor.execute(
        f"SELECT NVL(MAX({column_name}), {minimum}) + 1 FROM {table_name}"
    )
    return cursor.fetchone()[0]


def parse_datetime(value):
    if not value or not isinstance(value, str):
        raise ValueError("Invalid date.")

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).replace(tzinfo=None)


def get_player_role(cursor, player_id):
    """Always get the role from Oracle, not from frontend/session data."""

    cursor.execute("""
        SELECT PLAYER_ROLE
        FROM ES_PLAYERS
        WHERE PLAYER_ID = :1
    """, (player_id,))

    row = cursor.fetchone()

    if not row:
        return None

    return row[0]


def check_tournament_organizer(cursor, tournament_id, player_id):
    cursor.execute("""
        SELECT ORGANIZER_PLAYER_ID
        FROM ES_TOURNAMENTS
        WHERE TOURNAMENT_ID = :1
    """, (tournament_id,))

    row = cursor.fetchone()

    if not row:
        return "NOT_FOUND"

    if row[0] is None or int(row[0]) != int(player_id):
        return "FORBIDDEN"

    return "OK"


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/", methods=["GET"])
def home():
    return "Esports Tournament Management Backend is Running!"


# ==========================================
# SESSION DIAGNOSTIC
# ==========================================

@app.route("/session-check", methods=["GET"])
def session_check():
    return jsonify({
        "cookie_received": "esports_session_v1" in request.cookies,
        "session_recognized": "player_id" in session,
        "player_name_present": "player_name" in session,
        "message": (
            "Session is working."
            if "player_id" in session
            else "Flask cannot recognize the login session."
        )
    }), 200


# ==========================================
# PLAYER REGISTRATION
# ==========================================

@app.route("/register", methods=["POST"])
def register_player():

    data = request.get_json(silent=True) or {}

    player_name = data.get("player_name")
    email = data.get("email")
    password = data.get("password")
    player_role = data.get("player_role", "")

    if not all([player_name, email, password, player_role]):
        return jsonify({
            "error": "Please fill all required fields and select a role."
        }), 400

    if not all(isinstance(value, str) for value in [
        player_name, email, password, player_role
    ]):
        return jsonify({
            "error": "Invalid registration information."
        }), 400

    player_name = player_name.strip()
    email = email.strip()
    player_role = player_role.strip().upper()

    if not player_name or not email or len(password) < 8:
        return jsonify({
            "error": "Enter a name, email and password of at least 8 characters."
        }), 400

    if len(player_name) > 150 or len(email) > 100:
        return jsonify({
            "error": "Name or email is too long."
        }), 400

    if player_role not in ("CAPTAIN", "MEMBER"):
        return jsonify({
            "error": "Please select either CAPTAIN or MEMBER."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        player_id = get_next_id(cursor, "ES_PLAYERS", "PLAYER_ID")

        hashed_password = generate_password_hash(
            password,
            method="pbkdf2:sha256"
        )

        cursor.execute("""
            INSERT INTO ES_PLAYERS
            (
                PLAYER_ID,
                PLAYER_NAME,
                EMAIL,
                PASSWORD,
                PLAYER_ROLE
            )
            VALUES (:1, :2, :3, :4, :5)
        """, (
            player_id,
            player_name,
            email,
            hashed_password,
            player_role
        ))

        connection.commit()

        return jsonify({
            "message": "Player registered successfully!",
            "player": {
                "player_id": player_id,
                "player_name": player_name,
                "email": email,
                "player_role": player_role
            }
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "This email or player ID is already registered."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("REGISTRATION ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to register player."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# PLAYER LOGIN
# ==========================================

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "error": "Invalid login information."
        }), 400

    email = email.strip()

    if not email or not password:
        return jsonify({
            "error": "Please enter email and password."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PLAYER_ID, PLAYER_NAME, PASSWORD, PLAYER_ROLE
            FROM ES_PLAYERS
            WHERE LOWER(EMAIL) = LOWER(:email)
        """, {"email": email})

        player = cursor.fetchone()

        if player is None:
            return jsonify({
                "error": "Invalid email or password."
            }), 401

        player_id, player_name, stored_password, player_role = player

        if not check_password_hash(stored_password, password):
            return jsonify({
                "error": "Invalid email or password."
            }), 401

        # Create a fresh login session.
        session.clear()
        session.permanent = True

        session["player_id"] = int(player_id)
        session["player_name"] = player_name
        session["player_role"] = player_role

        return jsonify({
            "message": "Login successful!",
            "player_id": int(player_id),
            "player_name": player_name,
            "player_role": player_role
        }), 200

    except Exception:
        print("LOGIN ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to process login."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# CURRENT LOGGED-IN PLAYER
# ==========================================

@app.route("/current-user", methods=["GET"])
def current_user():

    if "player_id" not in session:
        return jsonify({
            "logged_in": False,
            "message": "No player is logged in."
        }), 401

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PLAYER_NAME, PLAYER_ROLE
            FROM ES_PLAYERS
            WHERE PLAYER_ID = :1
        """, (session["player_id"],))

        player = cursor.fetchone()

        if not player:
            session.clear()
            return jsonify({
                "logged_in": False,
                "message": "Player account not found."
            }), 404

        session["player_name"] = player[0]
        session["player_role"] = player[1]

        return jsonify({
            "logged_in": True,
            "player_id": session["player_id"],
            "player_name": player[0],
            "player_role": player[1]
        }), 200

    except Exception:
        print("CURRENT USER ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch current user."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# PLAYER LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "Logged out successfully!"
    }), 200


# ==========================================
# DISPLAY PLAYERS
# ==========================================

@app.route("/players", methods=["GET"])
def get_players():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PLAYER_ID, PLAYER_NAME, EMAIL, PLAYER_ROLE
            FROM ES_PLAYERS
            ORDER BY PLAYER_ID
        """)

        players = []

        for row in cursor.fetchall():
            players.append({
                "player_id": row[0],
                "player_name": row[1],
                "email": row[2],
                "player_role": row[3]
            })

        return jsonify(players)

    except Exception:
        print("FETCH PLAYERS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch players."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# CREATE TEAM
# ONLY CAPTAINS CAN CREATE TEAMS
# ==========================================

@app.route("/create-team", methods=["POST"])
@login_required
def create_team():

    data = request.get_json(silent=True) or {}

    team_name = data.get("team_name")
    game_name = data.get("game_name")
    member_ids = data.get("member_ids", [])

    if not isinstance(team_name, str) or not team_name.strip():
        return jsonify({
            "error": "Please enter a team name."
        }), 400

    if not isinstance(game_name, str) or not game_name.strip():
        return jsonify({
            "error": "Please select a game."
        }), 400

    if not isinstance(member_ids, list):
        return jsonify({
            "error": "Please provide a valid member list."
        }), 400

    try:
        member_ids = [int(pid) for pid in member_ids]
    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid player ID."
        }), 400

    captain_id = int(session["player_id"])

    if captain_id in member_ids:
        return jsonify({
            "error": "The captain is added automatically. Do not select the captain as a member."
        }), 400

    if len(member_ids) != len(set(member_ids)):
        return jsonify({
            "error": "A player cannot be added twice."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        captain_role = get_player_role(cursor, captain_id)

        if captain_role != "CAPTAIN":
            return jsonify({
                "error": "Only registered CAPTAIN accounts can create teams."
            }), 403

        cursor.execute("""
            SELECT GAME_ID
            FROM ES_GAMES
            WHERE LOWER(GAME_NAME) = LOWER(:1)
        """, (game_name.strip(),))

        game = cursor.fetchone()

        if not game:
            return jsonify({
                "error": "Game not found in the database."
            }), 404

        game_id = game[0]

        for player_id in member_ids:
            cursor.execute("""
                SELECT PLAYER_ROLE
                FROM ES_PLAYERS
                WHERE PLAYER_ID = :1
            """, (player_id,))

            player = cursor.fetchone()

            if not player:
                return jsonify({
                    "error": f"Player ID {player_id} does not exist."
                }), 400

            if player[0] != "MEMBER":
                return jsonify({
                    "error": f"Player ID {player_id} is not a MEMBER account."
                }), 400

        team_id = get_next_id(cursor, "ES_TEAMS", "TEAM_ID")

        cursor.execute("""
            INSERT INTO ES_TEAMS
            (TEAM_ID, TEAM_NAME, CAPTAIN_ID, GAME_ID)
            VALUES (:1, :2, :3, :4)
        """, (
            team_id,
            team_name.strip(),
            captain_id,
            game_id
        ))

        cursor.execute("""
            INSERT INTO ES_TEAM_MEMBERS
            (TEAM_ID, PLAYER_ID)
            VALUES (:1, :2)
        """, (team_id, captain_id))

        for player_id in member_ids:
            cursor.execute("""
                INSERT INTO ES_TEAM_MEMBERS
                (TEAM_ID, PLAYER_ID)
                VALUES (:1, :2)
            """, (team_id, player_id))

        connection.commit()

        return jsonify({
            "message": "Team created successfully!",
            "team": {
                "team_id": team_id,
                "team_name": team_name.strip(),
                "game_name": game_name,
                "captain_id": captain_id,
                "member_ids": [captain_id] + member_ids
            }
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        print("TEAM DATABASE CONSTRAINT ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Team name already exists or a database constraint was violated."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("TEAM CREATION ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to create team. Check the Flask terminal."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# MEMBER JOINS AN EXISTING TEAM
# ==========================================

@app.route("/join-team", methods=["POST"])
@login_required
def join_team():

    data = request.get_json(silent=True) or {}

    try:
        team_id = int(data.get("team_id"))
    except (ValueError, TypeError):
        return jsonify({
            "error": "Please provide a valid team ID."
        }), 400

    player_id = int(session["player_id"])

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        player_role = get_player_role(cursor, player_id)

        if player_role != "MEMBER":
            return jsonify({
                "error": "Only MEMBER accounts can join an existing team."
            }), 403

        cursor.execute("""
            SELECT TEAM_NAME
            FROM ES_TEAMS
            WHERE TEAM_ID = :1
        """, (team_id,))

        team = cursor.fetchone()

        if not team:
            return jsonify({
                "error": "Team not found."
            }), 404

        cursor.execute("""
            SELECT COUNT(*)
            FROM ES_TEAM_MEMBERS
            WHERE TEAM_ID = :1
              AND PLAYER_ID = :2
        """, (team_id, player_id))

        if cursor.fetchone()[0] > 0:
            return jsonify({
                "error": "You are already a member of this team."
            }), 409

        cursor.execute("""
            INSERT INTO ES_TEAM_MEMBERS
            (TEAM_ID, PLAYER_ID)
            VALUES (:1, :2)
        """, (team_id, player_id))

        connection.commit()

        return jsonify({
            "message": "You joined the team successfully!",
            "team_id": team_id,
            "team_name": team[0],
            "player_id": player_id
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "Unable to join team because of a database constraint."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("JOIN TEAM ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to join team."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# CAPTAIN ADDS A MEMBER TO THEIR TEAM
# ==========================================

@app.route("/add-team-member", methods=["POST"])
@login_required
def add_team_member():

    data = request.get_json(silent=True) or {}

    try:
        team_id = int(data.get("team_id"))
        member_id = int(data.get("player_id"))
    except (ValueError, TypeError):
        return jsonify({
            "error": "Please provide valid team and player IDs."
        }), 400

    captain_id = int(session["player_id"])

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        captain_role = get_player_role(cursor, captain_id)

        if captain_role != "CAPTAIN":
            return jsonify({
                "error": "Only CAPTAIN accounts can add team members."
            }), 403

        cursor.execute("""
            SELECT TEAM_NAME
            FROM ES_TEAMS
            WHERE TEAM_ID = :1
              AND CAPTAIN_ID = :2
        """, (team_id, captain_id))

        team = cursor.fetchone()

        if not team:
            return jsonify({
                "error": "You can only add members to your own team."
            }), 403

        member_role = get_player_role(cursor, member_id)

        if member_role is None:
            return jsonify({
                "error": "Player not found."
            }), 404

        if member_role != "MEMBER":
            return jsonify({
                "error": "Only MEMBER accounts can be added to a team."
            }), 400

        cursor.execute("""
            SELECT COUNT(*)
            FROM ES_TEAM_MEMBERS
            WHERE TEAM_ID = :1
              AND PLAYER_ID = :2
        """, (team_id, member_id))

        if cursor.fetchone()[0] > 0:
            return jsonify({
                "error": "This player is already in the team."
            }), 409

        cursor.execute("""
            INSERT INTO ES_TEAM_MEMBERS
            (TEAM_ID, PLAYER_ID)
            VALUES (:1, :2)
        """, (team_id, member_id))

        connection.commit()

        return jsonify({
            "message": "Member added successfully!",
            "team_id": team_id,
            "team_name": team[0],
            "player_id": member_id
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "A database constraint was violated."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("ADD TEAM MEMBER ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to add team member."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# DISPLAY TEAMS
# ==========================================

@app.route("/teams", methods=["GET"])
def get_teams():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                T.TEAM_ID,
                T.TEAM_NAME,
                T.CAPTAIN_ID,
                G.GAME_NAME
            FROM ES_TEAMS T
            JOIN ES_GAMES G
                ON T.GAME_ID = G.GAME_ID
            ORDER BY T.TEAM_ID
        """)

        rows = cursor.fetchall()
        teams = []

        for row in rows:
            team_id = row[0]

            cursor.execute("""
                SELECT PLAYER_ID
                FROM ES_TEAM_MEMBERS
                WHERE TEAM_ID = :1
                ORDER BY PLAYER_ID
            """, (team_id,))

            member_ids = [
                member[0] for member in cursor.fetchall()
            ]

            teams.append({
                "team_id": team_id,
                "team_name": row[1],
                "captain_id": row[2],
                "game_name": row[3],
                "member_ids": member_ids
            })

        return jsonify(teams)

    except Exception:
        print("FETCH TEAMS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch teams."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# CREATE TOURNAMENT
# ==========================================

@app.route("/create-tournament", methods=["POST"])
@login_required
def create_tournament():

    data = request.get_json(silent=True) or {}

    tournament_name = data.get("tournament_name")
    game_name = data.get("game_name")
    tournament_date = data.get("tournament_date")

    if not isinstance(tournament_name, str) or not tournament_name.strip():
        return jsonify({
            "error": "Please enter a tournament name."
        }), 400

    if not isinstance(game_name, str) or not game_name.strip() or not tournament_date:
        return jsonify({
            "error": "Please select a game and tournament date."
        }), 400

    try:
        tournament_date = datetime.strptime(
            tournament_date, "%Y-%m-%d"
        )
    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid tournament date."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT GAME_ID
            FROM ES_GAMES
            WHERE LOWER(GAME_NAME) = LOWER(:1)
        """, (game_name.strip(),))

        game = cursor.fetchone()

        if not game:
            return jsonify({
                "error": "Selected game does not exist."
            }), 404

        game_id = game[0]
        organizer_id = session["player_id"]

        tournament_id = get_next_id(
            cursor, "ES_TOURNAMENTS", "TOURNAMENT_ID", 100
        )

        cursor.execute("""
            INSERT INTO ES_TOURNAMENTS
            (
                TOURNAMENT_ID,
                GAME_ID,
                TOURNAMENT_NAME,
                TOURNAMENT_DATE,
                ORGANIZER_PLAYER_ID
            )
            VALUES (:1, :2, :3, :4, :5)
        """, (
            tournament_id,
            game_id,
            tournament_name.strip(),
            tournament_date,
            organizer_id
        ))

        connection.commit()

        return jsonify({
            "message": "Tournament scheduled successfully!",
            "tournament": {
                "tournament_id": tournament_id,
                "tournament_name": tournament_name.strip(),
                "game_name": game_name,
                "tournament_date": tournament_date.strftime("%Y-%m-%d"),
                "organizer_player_id": organizer_id
            }
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        print("TOURNAMENT CONSTRAINT ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Tournament could not be saved because of a database constraint."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("TOURNAMENT CREATION ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to schedule tournament."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# DISPLAY TOURNAMENTS
# ==========================================

@app.route("/tournaments", methods=["GET"])
def get_tournaments():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                T.TOURNAMENT_ID,
                T.TOURNAMENT_NAME,
                G.GAME_NAME,
                T.TOURNAMENT_DATE,
                T.ORGANIZER_PLAYER_ID
            FROM ES_TOURNAMENTS T
            JOIN ES_GAMES G
                ON T.GAME_ID = G.GAME_ID
            ORDER BY T.TOURNAMENT_ID
        """)

        tournaments = []

        for row in cursor.fetchall():
            tournaments.append({
                "tournament_id": row[0],
                "tournament_name": row[1],
                "game_name": row[2],
                "tournament_date": row[3].strftime("%Y-%m-%d"),
                "organizer_player_id": row[4]
            })

        return jsonify(tournaments)

    except Exception:
        print("FETCH TOURNAMENTS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch tournaments."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# REGISTER TEAM FOR TOURNAMENT
# ==========================================

@app.route("/register-team", methods=["POST"])
@login_required
def register_team():

    data = request.get_json(silent=True) or {}

    try:
        tournament_id = int(data.get("tournament_id"))
        team_id = int(data.get("team_id"))
    except (ValueError, TypeError):
        return jsonify({
            "error": "Please provide valid tournament and team IDs."
        }), 400

    player_id = int(session["player_id"])

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        player_role = get_player_role(cursor, player_id)

        if player_role != "CAPTAIN":
            return jsonify({
                "error": "Only CAPTAIN accounts can register teams."
            }), 403

        cursor.execute("""
            SELECT GAME_ID
            FROM ES_TOURNAMENTS
            WHERE TOURNAMENT_ID = :1
        """, (tournament_id,))

        tournament = cursor.fetchone()

        if not tournament:
            return jsonify({
                "error": "Tournament not found."
            }), 404

        tournament_game_id = tournament[0]

        cursor.execute("""
            SELECT CAPTAIN_ID, GAME_ID, TEAM_NAME
            FROM ES_TEAMS
            WHERE TEAM_ID = :1
        """, (team_id,))

        team = cursor.fetchone()

        if not team:
            return jsonify({
                "error": "Team not found."
            }), 404

        captain_id, team_game_id, team_name = team

        if int(captain_id) != player_id:
            return jsonify({
                "error": "Only the captain of this team can register it."
            }), 403

        if int(team_game_id) != int(tournament_game_id):
            return jsonify({
                "error": "This team cannot register because it plays a different game."
            }), 400

        cursor.execute("""
            INSERT INTO ES_TEAM_REGISTRATIONS
            (TOURNAMENT_ID, TEAM_ID)
            VALUES (:1, :2)
        """, (tournament_id, team_id))

        connection.commit()

        return jsonify({
            "message": "Team registered for tournament successfully!",
            "tournament_id": tournament_id,
            "team_id": team_id,
            "team_name": team_name
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "This team is already registered for this tournament."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("TEAM REGISTRATION ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to register team."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# DISPLAY TEAM REGISTRATIONS
# ==========================================

@app.route("/team-registrations", methods=["GET"])
def get_team_registrations():

    tournament_id = request.args.get("tournament_id")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if tournament_id:
            try:
                tournament_id = int(tournament_id)
            except ValueError:
                return jsonify({
                    "error": "Invalid tournament ID."
                }), 400

            cursor.execute("""
                SELECT
                    R.TOURNAMENT_ID,
                    T.TOURNAMENT_NAME,
                    R.TEAM_ID,
                    TM.TEAM_NAME,
                    TM.CAPTAIN_ID,
                    TO_CHAR(R.REGISTERED_AT, 'YYYY-MM-DD HH24:MI:SS')
                FROM ES_TEAM_REGISTRATIONS R
                JOIN ES_TOURNAMENTS T
                    ON R.TOURNAMENT_ID = T.TOURNAMENT_ID
                JOIN ES_TEAMS TM
                    ON R.TEAM_ID = TM.TEAM_ID
                WHERE R.TOURNAMENT_ID = :1
                ORDER BY TM.TEAM_NAME
            """, (tournament_id,))

        else:
            cursor.execute("""
                SELECT
                    R.TOURNAMENT_ID,
                    T.TOURNAMENT_NAME,
                    R.TEAM_ID,
                    TM.TEAM_NAME,
                    TM.CAPTAIN_ID,
                    TO_CHAR(R.REGISTERED_AT, 'YYYY-MM-DD HH24:MI:SS')
                FROM ES_TEAM_REGISTRATIONS R
                JOIN ES_TOURNAMENTS T
                    ON R.TOURNAMENT_ID = T.TOURNAMENT_ID
                JOIN ES_TEAMS TM
                    ON R.TEAM_ID = TM.TEAM_ID
                ORDER BY R.TOURNAMENT_ID, TM.TEAM_NAME
            """)

        registrations = []

        for row in cursor.fetchall():
            registrations.append({
                "tournament_id": row[0],
                "tournament_name": row[1],
                "team_id": row[2],
                "team_name": row[3],
                "captain_id": row[4],
                "registered_at": row[5]
            })

        return jsonify(registrations)

    except Exception:
        print("FETCH TEAM REGISTRATIONS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch team registrations."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# SCHEDULE TEAM MATCH
# ==========================================

@app.route("/schedule-match", methods=["POST"])
@login_required
def schedule_match():

    data = request.get_json(silent=True) or {}

    try:
        tournament_id = int(data.get("tournament_id"))
        team1_id = int(data.get("team1_id"))
        team2_id = int(data.get("team2_id"))
        match_date = parse_datetime(data.get("match_date"))

    except (ValueError, TypeError):
        return jsonify({
            "error": "Enter valid tournament, team IDs and match date."
        }), 400

    if team1_id == team2_id:
        return jsonify({
            "error": "A team cannot play against itself."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        organizer_status = check_tournament_organizer(
            cursor, tournament_id, session["player_id"]
        )

        if organizer_status == "NOT_FOUND":
            return jsonify({
                "error": "Tournament not found."
            }), 404

        if organizer_status == "FORBIDDEN":
            return jsonify({
                "error": "Only the tournament organiser can schedule matches."
            }), 403

        cursor.execute("""
            SELECT COUNT(*)
            FROM ES_TEAM_REGISTRATIONS
            WHERE TOURNAMENT_ID = :1
              AND TEAM_ID IN (:2, :3)
        """, (tournament_id, team1_id, team2_id))

        if cursor.fetchone()[0] != 2:
            return jsonify({
                "error": "Both teams must be registered for this tournament."
            }), 400

        match_id = get_next_id(cursor, "ES_MATCHES", "MATCH_ID")

        cursor.execute("""
            INSERT INTO ES_MATCHES
            (
                MATCH_ID,
                TOURNAMENT_ID,
                MATCH_DATE,
                TEAM1_ID,
                TEAM2_ID
            )
            VALUES (:1, :2, :3, :4, :5)
        """, (
            match_id,
            tournament_id,
            match_date,
            team1_id,
            team2_id
        ))

        connection.commit()

        return jsonify({
            "message": "Team match scheduled successfully!",
            "match": {
                "match_id": match_id,
                "tournament_id": tournament_id,
                "team1_id": team1_id,
                "team2_id": team2_id,
                "match_date": match_date.strftime("%Y-%m-%d %H:%M:%S")
            }
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "A database constraint was violated."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("SCHEDULE MATCH ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to schedule match."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# DISPLAY TEAM MATCHES
# ==========================================

@app.route("/team-matches", methods=["GET"])
def get_team_matches():

    tournament_id = request.args.get("tournament_id")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            SELECT
                M.MATCH_ID,
                M.TOURNAMENT_ID,
                T.TOURNAMENT_NAME,
                M.TEAM1_ID,
                A.TEAM_NAME,
                M.TEAM2_ID,
                B.TEAM_NAME,
                M.TEAM1_SCORE,
                M.TEAM2_SCORE,
                M.WINNER_TEAM_ID,
                TO_CHAR(M.MATCH_DATE, 'YYYY-MM-DD HH24:MI:SS')
            FROM ES_MATCHES M
            JOIN ES_TOURNAMENTS T
                ON M.TOURNAMENT_ID = T.TOURNAMENT_ID
            LEFT JOIN ES_TEAMS A
                ON M.TEAM1_ID = A.TEAM_ID
            LEFT JOIN ES_TEAMS B
                ON M.TEAM2_ID = B.TEAM_ID
            WHERE M.TEAM1_ID IS NOT NULL
              AND M.TEAM2_ID IS NOT NULL
        """

        if tournament_id:
            try:
                tournament_id = int(tournament_id)
            except ValueError:
                return jsonify({
                    "error": "Invalid tournament ID."
                }), 400

            query += " AND M.TOURNAMENT_ID = :1"

            cursor.execute(
                query + " ORDER BY M.MATCH_DATE",
                (tournament_id,)
            )
        else:
            cursor.execute(query + " ORDER BY M.MATCH_DATE")

        matches = []

        for row in cursor.fetchall():
            matches.append({
                "match_id": row[0],
                "tournament_id": row[1],
                "tournament_name": row[2],
                "team1_id": row[3],
                "team1_name": row[4],
                "team2_id": row[5],
                "team2_name": row[6],
                "team1_score": row[7],
                "team2_score": row[8],
                "winner_team_id": row[9],
                "match_date": row[10],
                "completed": row[7] is not None and row[8] is not None
            })

        return jsonify(matches)

    except Exception:
        print("FETCH TEAM MATCHES ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch team matches."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# RECORD TEAM MATCH RESULT
# ==========================================

@app.route("/record-team-result", methods=["POST"])
@login_required
def record_team_result():

    data = request.get_json(silent=True) or {}

    try:
        match_id = int(data.get("match_id"))
        team1_score = int(data.get("team1_score"))
        team2_score = int(data.get("team2_score"))

    except (ValueError, TypeError):
        return jsonify({
            "error": "Enter a valid match ID and both scores."
        }), 400

    if team1_score < 0 or team2_score < 0:
        return jsonify({
            "error": "Scores cannot be negative."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                M.TOURNAMENT_ID,
                M.TEAM1_ID,
                M.TEAM2_ID
            FROM ES_MATCHES M
            WHERE M.MATCH_ID = :1
              AND M.TEAM1_ID IS NOT NULL
              AND M.TEAM2_ID IS NOT NULL
        """, (match_id,))

        match = cursor.fetchone()

        if not match:
            return jsonify({
                "error": "Team match not found."
            }), 404

        tournament_id, team1_id, team2_id = match

        organizer_status = check_tournament_organizer(
            cursor, tournament_id, session["player_id"]
        )

        if organizer_status != "OK":
            return jsonify({
                "error": "Only the tournament organiser can record this result."
            }), 403

        if team1_score > team2_score:
            winner_team_id = team1_id
        elif team2_score > team1_score:
            winner_team_id = team2_id
        else:
            winner_team_id = None

        cursor.execute("""
            UPDATE ES_MATCHES
            SET TEAM1_SCORE = :1,
                TEAM2_SCORE = :2,
                WINNER_TEAM_ID = :3
            WHERE MATCH_ID = :4
        """, (
            team1_score,
            team2_score,
            winner_team_id,
            match_id
        ))

        connection.commit()

        return jsonify({
            "message": "Team match result saved successfully!",
            "match_id": match_id,
            "team1_score": team1_score,
            "team2_score": team2_score,
            "winner_team_id": winner_team_id,
            "result": (
                "Draw" if winner_team_id is None
                else "Team 1 won" if winner_team_id == team1_id
                else "Team 2 won"
            )
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        print("RECORD TEAM RESULT ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to save team match result."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# TOURNAMENT STANDINGS
# ==========================================

@app.route("/tournament-standings", methods=["GET"])
def tournament_standings():

    tournament_id = request.args.get("tournament_id")

    if not tournament_id:
        return jsonify({
            "error": "Please provide a tournament_id."
        }), 400

    try:
        tournament_id = int(tournament_id)
    except ValueError:
        return jsonify({
            "error": "Invalid tournament ID."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT TOURNAMENT_NAME
            FROM ES_TOURNAMENTS
            WHERE TOURNAMENT_ID = :1
        """, (tournament_id,))

        tournament = cursor.fetchone()

        if not tournament:
            return jsonify({
                "error": "Tournament not found."
            }), 404

        cursor.execute("""
            WITH TEAM_SCORES AS (
                SELECT
                    TEAM_ID,
                    SUM(POINTS_FOR) AS POINTS_FOR,
                    SUM(POINTS_AGAINST) AS POINTS_AGAINST,
                    SUM(WINS) AS WINS,
                    COUNT(*) AS MATCHES_PLAYED
                FROM (
                    SELECT
                        TEAM1_ID AS TEAM_ID,
                        TEAM1_SCORE AS POINTS_FOR,
                        TEAM2_SCORE AS POINTS_AGAINST,
                        CASE
                            WHEN WINNER_TEAM_ID = TEAM1_ID THEN 1
                            ELSE 0
                        END AS WINS
                    FROM ES_MATCHES
                    WHERE TOURNAMENT_ID = :1
                      AND TEAM1_ID IS NOT NULL
                      AND TEAM2_ID IS NOT NULL
                      AND TEAM1_SCORE IS NOT NULL
                      AND TEAM2_SCORE IS NOT NULL

                    UNION ALL

                    SELECT
                        TEAM2_ID AS TEAM_ID,
                        TEAM2_SCORE AS POINTS_FOR,
                        TEAM1_SCORE AS POINTS_AGAINST,
                        CASE
                            WHEN WINNER_TEAM_ID = TEAM2_ID THEN 1
                            ELSE 0
                        END AS WINS
                    FROM ES_MATCHES
                    WHERE TOURNAMENT_ID = :2
                      AND TEAM1_ID IS NOT NULL
                      AND TEAM2_ID IS NOT NULL
                      AND TEAM1_SCORE IS NOT NULL
                      AND TEAM2_SCORE IS NOT NULL
                )
                GROUP BY TEAM_ID
            )
            SELECT
                TM.TEAM_ID,
                TM.TEAM_NAME,
                NVL(S.MATCHES_PLAYED, 0),
                NVL(S.WINS, 0),
                NVL(S.POINTS_FOR, 0),
                NVL(S.POINTS_AGAINST, 0),
                NVL(S.POINTS_FOR, 0) - NVL(S.POINTS_AGAINST, 0)
            FROM ES_TEAM_REGISTRATIONS R
            JOIN ES_TEAMS TM
                ON R.TEAM_ID = TM.TEAM_ID
            LEFT JOIN TEAM_SCORES S
                ON TM.TEAM_ID = S.TEAM_ID
            WHERE R.TOURNAMENT_ID = :3
            ORDER BY
                NVL(S.WINS, 0) DESC,
                NVL(S.POINTS_FOR, 0) - NVL(S.POINTS_AGAINST, 0) DESC,
                NVL(S.POINTS_FOR, 0) DESC,
                TM.TEAM_NAME
        """, (
            tournament_id,
            tournament_id,
            tournament_id
        ))

        standings = []

        for index, row in enumerate(cursor.fetchall(), start=1):
            standings.append({
                "rank": index,
                "team_id": row[0],
                "team_name": row[1],
                "matches_played": row[2],
                "wins": row[3],
                "points_for": row[4],
                "points_against": row[5],
                "points_difference": row[6]
            })

        return jsonify({
            "tournament_id": tournament_id,
            "tournament_name": tournament[0],
            "standings": standings
        }), 200

    except Exception:
        print("TOURNAMENT STANDINGS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to calculate tournament standings."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# ADD INDIVIDUAL MATCH RESULT
# ==========================================

@app.route("/add-result", methods=["POST"])
def add_result():

    data = request.get_json(silent=True) or {}

    tournament_id = data.get("tournament_id")
    player_id = data.get("player_id")
    match_date = data.get("match_date")
    points = data.get("points")

    if not all([
        tournament_id,
        player_id,
        match_date,
        points is not None
    ]):
        return jsonify({
            "error": "Please fill all required fields."
        }), 400

    try:
        tournament_id = int(tournament_id)
        player_id = int(player_id)
        points = int(points)

        if not isinstance(match_date, str):
            raise ValueError("Invalid date.")

        match_date = datetime.fromisoformat(
            match_date.replace("Z", "+00:00")
        ).replace(tzinfo=None)

    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "error": "Invalid input. Check the date, player and points."
        }), 400

    if points < 0:
        return jsonify({
            "error": "Points cannot be negative."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT TOURNAMENT_NAME
            FROM ES_TOURNAMENTS
            WHERE TOURNAMENT_ID = :1
        """, (tournament_id,))

        tournament_row = cursor.fetchone()

        if not tournament_row:
            return jsonify({
                "error": "Tournament not found."
            }), 404

        tournament_name = tournament_row[0]

        cursor.execute("""
            SELECT PLAYER_NAME
            FROM ES_PLAYERS
            WHERE PLAYER_ID = :1
        """, (player_id,))

        player_row = cursor.fetchone()

        if not player_row:
            return jsonify({
                "error": "Player not found."
            }), 404

        player_name = player_row[0]

        match_id = get_next_id(cursor, "ES_MATCHES", "MATCH_ID")
        result_id = get_next_id(cursor, "ES_MATCH_RESULTS", "RESULT_ID")

        cursor.execute("""
            INSERT INTO ES_MATCHES
            (MATCH_ID, TOURNAMENT_ID, MATCH_DATE)
            VALUES (:1, :2, :3)
        """, (
            match_id,
            tournament_id,
            match_date
        ))

        cursor.execute("""
            INSERT INTO ES_MATCH_RESULTS
            (RESULT_ID, MATCH_ID, PLAYER_ID, POINTS)
            VALUES (:1, :2, :3, :4)
        """, (
            result_id,
            match_id,
            player_id,
            points
        ))

        connection.commit()

        return jsonify({
            "message": "Match result saved successfully!",
            "result": {
                "result_id": result_id,
                "match_id": match_id,
                "tournament_id": tournament_id,
                "tournament_name": tournament_name,
                "player_id": player_id,
                "player_name": player_name,
                "match_date": match_date.strftime("%Y-%m-%d %H:%M:%S"),
                "points": points
            }
        }), 201

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "A database constraint was violated."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("ADD MATCH RESULT ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to save match result. Check the Flask terminal."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# DISPLAY INDIVIDUAL MATCH RESULTS
# ==========================================

@app.route("/results", methods=["GET"])
def get_results():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                R.RESULT_ID,
                M.MATCH_ID,
                T.TOURNAMENT_ID,
                T.TOURNAMENT_NAME,
                P.PLAYER_ID,
                P.PLAYER_NAME,
                TO_CHAR(M.MATCH_DATE, 'YYYY-MM-DD HH24:MI:SS'),
                R.POINTS
            FROM ES_MATCH_RESULTS R
            JOIN ES_MATCHES M
                ON R.MATCH_ID = M.MATCH_ID
            JOIN ES_TOURNAMENTS T
                ON M.TOURNAMENT_ID = T.TOURNAMENT_ID
            JOIN ES_PLAYERS P
                ON R.PLAYER_ID = P.PLAYER_ID
            ORDER BY M.MATCH_DATE DESC, R.RESULT_ID DESC
        """)

        results = []

        for row in cursor.fetchall():
            results.append({
                "result_id": row[0],
                "match_id": row[1],
                "tournament_id": row[2],
                "tournament_name": row[3],
                "player_id": row[4],
                "player_name": row[5],
                "match_date": row[6],
                "points": row[7]
            })

        return jsonify(results)

    except Exception:
        print("FETCH MATCH RESULTS ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to fetch match results."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# PLAYER DASHBOARD
# ==========================================

@app.route("/dashboard", methods=["GET"])
@login_required
def player_dashboard():

    player_id = session["player_id"]

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PLAYER_ID, PLAYER_NAME, EMAIL, PLAYER_ROLE
            FROM ES_PLAYERS
            WHERE PLAYER_ID = :1
        """, (player_id,))

        player = cursor.fetchone()

        if not player:
            session.clear()

            return jsonify({
                "error": "Player account not found."
            }), 404

        session["player_role"] = player[3]

        cursor.execute("""
            SELECT
                COUNT(DISTINCT R.MATCH_ID),
                NVL(SUM(R.POINTS), 0)
            FROM ES_MATCH_RESULTS R
            WHERE R.PLAYER_ID = :1
        """, (player_id,))

        stats = cursor.fetchone()

        matches_played = stats[0] or 0
        total_points = stats[1] or 0

        cursor.execute("""
            SELECT PLAYER_RANK
            FROM (
                SELECT
                    P.PLAYER_ID,
                    RANK() OVER (
                        ORDER BY NVL(SUM(R.POINTS), 0) DESC
                    ) AS PLAYER_RANK
                FROM ES_PLAYERS P
                LEFT JOIN ES_MATCH_RESULTS R
                    ON P.PLAYER_ID = R.PLAYER_ID
                GROUP BY P.PLAYER_ID
            )
            WHERE PLAYER_ID = :1
        """, (player_id,))

        rank_row = cursor.fetchone()
        leaderboard_rank = rank_row[0] if rank_row else None

        cursor.execute("""
            SELECT
                T.TEAM_ID,
                T.TEAM_NAME,
                G.GAME_NAME
            FROM ES_TEAMS T
            JOIN ES_TEAM_MEMBERS TM
                ON T.TEAM_ID = TM.TEAM_ID
            JOIN ES_GAMES G
                ON T.GAME_ID = G.GAME_ID
            WHERE TM.PLAYER_ID = :1
            ORDER BY T.TEAM_ID
        """, (player_id,))

        teams = []

        for row in cursor.fetchall():
            teams.append({
                "team_id": row[0],
                "team_name": row[1],
                "game_name": row[2]
            })

        cursor.execute("""
            SELECT
                T.TOURNAMENT_ID,
                T.TOURNAMENT_NAME,
                G.GAME_NAME,
                TO_CHAR(T.TOURNAMENT_DATE, 'YYYY-MM-DD')
            FROM ES_REGISTRATIONS R
            JOIN ES_TOURNAMENTS T
                ON R.TOURNAMENT_ID = T.TOURNAMENT_ID
            JOIN ES_GAMES G
                ON T.GAME_ID = G.GAME_ID
            WHERE R.PLAYER_ID = :1
            ORDER BY T.TOURNAMENT_DATE DESC
        """, (player_id,))

        tournaments = []

        for row in cursor.fetchall():
            tournaments.append({
                "tournament_id": row[0],
                "tournament_name": row[1],
                "game_name": row[2],
                "tournament_date": row[3],
                "registration_type": "Individual"
            })

        cursor.execute("""
            SELECT
                T.TOURNAMENT_ID,
                T.TOURNAMENT_NAME,
                G.GAME_NAME,
                TO_CHAR(T.TOURNAMENT_DATE, 'YYYY-MM-DD'),
                TM.TEAM_NAME
            FROM ES_TEAM_REGISTRATIONS R
            JOIN ES_TOURNAMENTS T
                ON R.TOURNAMENT_ID = T.TOURNAMENT_ID
            JOIN ES_TEAMS TM
                ON R.TEAM_ID = TM.TEAM_ID
            JOIN ES_GAMES G
                ON T.GAME_ID = G.GAME_ID
            WHERE TM.CAPTAIN_ID = :1
            ORDER BY T.TOURNAMENT_DATE DESC
        """, (player_id,))

        for row in cursor.fetchall():
            tournaments.append({
                "tournament_id": row[0],
                "tournament_name": row[1],
                "game_name": row[2],
                "tournament_date": row[3],
                "team_name": row[4],
                "registration_type": "Team"
            })

        cursor.execute("""
            SELECT
                M.MATCH_ID,
                T.TOURNAMENT_NAME,
                TO_CHAR(M.MATCH_DATE, 'YYYY-MM-DD HH24:MI'),
                R.POINTS
            FROM ES_MATCH_RESULTS R
            JOIN ES_MATCHES M
                ON R.MATCH_ID = M.MATCH_ID
            JOIN ES_TOURNAMENTS T
                ON M.TOURNAMENT_ID = T.TOURNAMENT_ID
            WHERE R.PLAYER_ID = :1
            ORDER BY M.MATCH_DATE DESC
            FETCH FIRST 5 ROWS ONLY
        """, (player_id,))

        recent_matches = []

        for row in cursor.fetchall():
            recent_matches.append({
                "match_id": row[0],
                "tournament_name": row[1],
                "match_date": row[2],
                "points": row[3]
            })

        return jsonify({
            "player": {
                "player_id": player[0],
                "player_name": player[1],
                "email": player[2],
                "player_role": player[3]
            },
            "statistics": {
                "matches_played": matches_played,
                "total_points": total_points,
                "tournaments_registered": len(tournaments),
                "teams_joined": len(teams),
                "leaderboard_rank": leaderboard_rank
            },
            "teams": teams,
            "tournaments": tournaments,
            "recent_matches": recent_matches
        }), 200

    except Exception:
        print("DASHBOARD ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to load player dashboard."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# VIEW PLAYER PROFILE
# ==========================================

@app.route("/profile", methods=["GET"])
@login_required
def get_profile():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PLAYER_ID, PLAYER_NAME, EMAIL, PLAYER_ROLE
            FROM ES_PLAYERS
            WHERE PLAYER_ID = :1
        """, (session["player_id"],))

        player = cursor.fetchone()

        if not player:
            return jsonify({
                "error": "Player not found."
            }), 404

        session["player_role"] = player[3]

        return jsonify({
            "player_id": player[0],
            "player_name": player[1],
            "email": player[2],
            "player_role": player[3]
        }), 200

    except Exception:
        print("PROFILE ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to load profile."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# UPDATE PLAYER PROFILE
# ==========================================

@app.route("/update-profile", methods=["PUT"])
@login_required
def update_profile():

    data = request.get_json(silent=True) or {}

    player_name = data.get("player_name", "")
    email = data.get("email", "")

    if not isinstance(player_name, str) or not isinstance(email, str):
        return jsonify({
            "error": "Invalid profile information."
        }), 400

    player_name = player_name.strip()
    email = email.strip()

    if not player_name or not email:
        return jsonify({
            "error": "Player name and email are required."
        }), 400

    if len(player_name) > 150 or len(email) > 100:
        return jsonify({
            "error": "Player name or email is too long."
        }), 400

    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({
            "error": "Please enter a valid email."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        player_id = session["player_id"]

        cursor.execute("""
            SELECT PLAYER_ID
            FROM ES_PLAYERS
            WHERE LOWER(EMAIL) = LOWER(:1)
              AND PLAYER_ID <> :2
        """, (email, player_id))

        if cursor.fetchone():
            return jsonify({
                "error": "This email is already used by another player."
            }), 409

        cursor.execute("""
            UPDATE ES_PLAYERS
            SET PLAYER_NAME = :1,
                EMAIL = :2
            WHERE PLAYER_ID = :3
        """, (player_name, email, player_id))

        if cursor.rowcount == 0:
            return jsonify({
                "error": "Player not found."
            }), 404

        connection.commit()
        session["player_name"] = player_name

        return jsonify({
            "message": "Profile updated successfully!",
            "player": {
                "player_id": player_id,
                "player_name": player_name,
                "email": email
            }
        }), 200

    except oracledb.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "This email is already registered."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        print("UPDATE PROFILE ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to update profile."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# CHANGE PLAYER PASSWORD
# ==========================================

@app.route("/change-password", methods=["POST"])
@login_required
def change_password():

    data = request.get_json(silent=True) or {}

    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")

    if not isinstance(current_password, str) or not isinstance(new_password, str):
        return jsonify({
            "error": "Invalid password information."
        }), 400

    if not current_password or not new_password:
        return jsonify({
            "error": "Please enter both passwords."
        }), 400

    if len(new_password) < 8:
        return jsonify({
            "error": "New password must contain at least 8 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT PASSWORD
            FROM ES_PLAYERS
            WHERE PLAYER_ID = :1
        """, (session["player_id"],))

        player = cursor.fetchone()

        if not player:
            return jsonify({
                "error": "Player not found."
            }), 404

        stored_password = player[0]

        if not check_password_hash(stored_password, current_password):
            return jsonify({
                "error": "Current password is incorrect."
            }), 401

        hashed_password = generate_password_hash(
            new_password,
            method="pbkdf2:sha256"
        )

        cursor.execute("""
            UPDATE ES_PLAYERS
            SET PASSWORD = :1
            WHERE PLAYER_ID = :2
        """, (hashed_password, session["player_id"]))

        connection.commit()

        return jsonify({
            "message": "Password changed successfully!"
        }), 200

    except Exception:
        if connection:
            connection.rollback()

        print("CHANGE PASSWORD ERROR:")
        traceback.print_exc()

        return jsonify({
            "error": "Unable to change password."
        }), 500

    finally:
        close_database(cursor, connection)


# ==========================================
# START FLASK SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True
    )