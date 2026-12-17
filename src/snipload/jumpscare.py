"""Fertiges Jumpscare-Video: oben die Facecam-Reaktion, unten das Clown-Meme - geschnitten wie von Hand.

- Das Meme laeuft von vorne. Die Reaktion wird so gelegt, dass ihr Schrei (der Ton aus dem Stream) 0,4 s vor dem
  Schnitt aufs Evan-Bild kommt - so wie im Short "Bro had no idea...". Dann zuckt er, wenn der Clown voll da ist.
- Ton: bis kurz vor dem Schrei der Ton vom Meme, ab da der Original-Ton der Reaktion (Schrei, "are you okay?").
- Ende: wenn die Reaktion endet, gut eine Sekunde nach dem Schnitt aufs Evan-Bild.
- Mehrere Memes: hintereinander in einem Video, jedes mit einer anderen Reaktion.
- Kein Titel, kein Wasserzeichen - das kommt in After Effects dazu.

Reaktionen kommen aus der Facecam-Sammlung (facefind): Clips mit
  "jumpscare": {"schrei": 7.92, "ton_ab": 7.74, "zucken": 8.15, "ab": 0.0, "ende": 9.37, "ruhig": [0.1, 7.0]}
(Sekunden im Clip): Schrei-Einsatz, ab wann sein Ton laeuft, Zucken, erster brauchbarer Moment, Ende, ruhiger Teil.
Reicht der Vorlauf eines Clips fuer ein langes Meme nicht, wartet er im ruhigen Stueck ab "ab": das laeuft vor und
zurueck, aber nicht stur hin und her, sondern mit wechselnden Laengen und kurzen Haltepunkten an den Wenden - so faellt
das Loopen nicht auf ("so unauffaellig wie moeglich").
"clown_ton": true = im Ton der Reaktion hoert man den Clown aus dem Stream - die kommt nur unter Clown-Memes
(meme "clown": true), unter Spinnen & Co. nimmt der Plan eine Reaktion ohne Clown-Ton.
"""
import base64
import os
import random
import shutil
import subprocess
import tempfile

from . import finish, tools
from .util import NO_WINDOW, clean_env, safe_filename

W, H, CAM_H = 1080, 1920, 606
MEME_H = H - CAM_H          # 1314
FPS = 60
SCREAM_BEFORE_CUT = 0.40    # Schrei der Reaktion so lange vor dem Schnitt aufs Evan-Bild (gemessen im Original-Short)
MEME_TOP = 0.10             # so viel vom 9:16-Meme oben weg (Rest unten) - Texte oben bleiben meist sichtbar
TAIL_MAX = 1.7              # hoechstens so lange nach dem Schrei weiter (Reaktion + "are you okay?")
FADE_OUT, FADE_IN = 0.012, 0.006


class JumpscareError(Exception):
    pass


# ------------------------------------------------------------------ Wann knallt es im Meme?
# Kleine Vorlagen (36x64 Pixel, RGB) aus einem der Clown-TikToks: das Bild nach dem Jumpscare (Evan im weissen Hemd,
# hinter ihm der Clown mit roten Augen - "are you okay?") und die Nahaufnahme des Clowns. Bei allen Clown-Videos gleich.
_TW, _TH = 36, 64
_TMPL = {
    "evan": (
    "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"
    "DJ1NDJ2dTN2NPM3djXrKemkZOXra+zz8rG19LPsJ6ULhsSSCohUjUsPychTDQuPSUfOyIcPyknQy0qMB8ZKBcRLyEaOiwlOy0mOy0mNCEbMR8Z"
    "OyUgRS8qTTcvUTszW0Qza1NCgmxQiXNX2NPM0s3G2tbP2dTN19LL0czFiImSoKGrqKioy8vLxLOsOCcgNxwTNhsSNR8XOCIaOCIcOiMeMSAaLR"
    "sWJxkRLR8XNykiPjApPC4nPC4nOygiOCYgQy0oSjQvUDstV0I0X0g0bldDgmxQg21R39rR0MvC29fN2dTL1NDG2NPKt7rAgYOJoaSnzM/S2MbA"
    "STcwPCMbOiEZLhwWKhkSKhkSKhkSJxkRKRsTLB4WNiggQS8pRDMtRjQtSjcwTTs0TTs0VD40Vj81WUQ0YEs7ZEw4b1hEgWtPgmxQ5N/W0czD19"
    "LJ2tbM1NDG1tHI2NbUvry7f4KIyszS5dfPU0U9PychPSUfMSAaLx4YLhwWLRsULB4WLiAYMyUcPC4mRDMsSjgxUT4zUj80UkExUkExWUQ0XUg3"
    "XUg2X0o4YUo2bVZCfmhMhG5S5+LZ1tHI0s3E2tbM1NDJ1tHK19LL5uHayMXE1tPS6d3Se25kRi4mPiYeNyUfNiMeMSMbNCYeNScfNCYeNScgPS"
    "8oRTQqTDsxUkExUkExUkEvUkEvVkEwWEMzWUIwWUIwW0Qwa1M/f2hQhm9X6+bd2tbM0MvC2NPK0s3G08/I1NDJ4NvU29jR3dnS697RnZCDUzsw"
    "QSgePyklPSciNiMeNiMeNCYfNCYfNScgPS8oRTQoTz0xVkEwVD8vVD8vVD8vVD8vVD8vVD0sUTooVj4qZ1A8fWZNiHBY7ejf4NvSzcnA0czD0M"
    "vE0s3G1NDJ2tbP2dbP3dnS697Rg3ZpUTosRC0fRC4pQiwnNiMcNSIbNiUfNiUfNScgPS8oRjQoUD0xVkEwVkEwWEEvVz8uVD8uVD8uUTooTzcm"
    "Vz0qZUs4eF9IiG5X7ejf5N/W0MvCzMi+0MvC08/F1tHK2NPM2dbP29jR6+HTc2lbSzQmSDAiRjAqRjAqPCMeOiEbOCYgOygiNiggPC4mSDUpTT"
    "svVkEwVkEwV0IwVkEvWkMxWEEvSjMhRi8eVjwpYkk2d15GhWxU7Ofe5eDX08/Fy8a9z8rB1NDG1tHK19LL2dbP2tfQ7uXZcWhdSTEjSjMlSzMq"
    "SzMqPiYgOiEbPSchQSolOigfPi0jSDYnSzoqVkEwV0IxWkMzX0g3Z1A+WUIwSzQiSjMhVj4qYks3d2BIgWlR6eXb5N/W1tHIzMi+z8rB1NDG19"
    "LJ1tHI2dTN2tbP8OfefHNpSDAiSjMlTDQpSzMoPiYgOyIcQSggRCwjPCobPy4fRjUmSjgpVD8vW0Y2YUo4aFE/aVI+Vj4qUTooVD0sWkMvaVI+"
    "eGFJemJK6OTa4t7U1tHIzcnAzcnA08/F19LJ1tHI2tbP2dTN7+bdhXxzTzcnXkY2UjovTTUqQSgiOyIcQikjSC8pPy0hQS4iSjUnTDcpVj4uYE"
    "k4Z1A8bFRBXkY1TzcmUTomWUIuZEw2bVY/dmBEdF5C6eXb4NvS19LJz8rBzMi+08/F2NPK19LJ2NPM19LL7+Laj4J6Zk89jXZla1NDUzwsQikh"
    "PCMbQyolSjEsRjAoRC4mSzUqTDYsVj4tX0g2aFE9a1M/W0QzTzcmUTomWkMvZk82bVY9dmBBdV8/7Ofe4NvS2NPK0czDzMi+1NDG2NPK19LJ19"
    "PM19PM697TiXxxb1hGmIFvgWlYXkY1QyoiPSUcQSoiSTMqSzMqSTAoTTYoUDgqVj4tX0g2Zk87ZU06X0g0Vz8sUzwqWkMxZ080cVk+fWVEfWVE"
    "7Ofe4NvS2dTK0s3Dy8a908/F2dTL2dTL1tLL1NHK5NrPhn1xgWlYmIFvkHhnZU08QyoiPSUcQSoiSzUtUDcvSzMqTDcpTzosVz8uYEk3aVI+YU"
    "o2XUMuX0UwXUMwYkk2aFA1cFg9f2VEim9P7ejf4NvS29fN19LJy8a908/F2NPK2NPK1tLL1tLL3tTJm5KGl39umYJwkntpZU08QyoiPiYeRS0l"
    "TzYuUTgwUTgwTzosUDstVD0sWkMxZkw3XUMuVDsmYkk0ZUs2Zkw3Z08zbVQ4e2A9i3BN7ejf4d3T39rQ3djNzMi+0s3E2NPK2dTL2NTN1tLL29"
    "LGq6GWpIx2nYVvkHhiYks1Ri4jQyogSC8nTzYuUzswUzswTzosTzosUTooVD0sXUMuVz0oVjwnZUs2aFE4YkszZEstaFAxdls4jXNQ7Ofe5N/W"
    "4d3S4NvRzMi+0MvC2NPM3tnS2dbP1tLL29LGm5KGnoZun4hvkntlYks1RjEhRC8fSTMoTzguVD0tVj4uTzcnSjMiSzQiUTooWEEqWUIsWkEpX0"
    "UuaE83XUMsV0EhYkwtcVYzn4Ng7ung5+LZ4t7U4t7Uz8rBzcnA29fQ4d3W29jR1tLL3dPIjIN3ln5moYpxjXZgYEkzSjUlSDMiTDYsUDovVj4u"
    "VD0tTDUlRi8fSDAfUTooWkMtXUUvXUYqXkgsXUQpTzYbTDYZW0Uod1kxoYNb7+vh6eXb5N/W5uHY0czDzcnA3djR5N/Y29rT0tHK3tTJjYR4mo"
    "Nrp5B3f2hSWUIsSzYmSDMiTTgoUDsqVD8vUz4uSzYmQy4eSDAfVD0sXUUvYUo0YUsvVj8jTzYbSTAWUjoeXkUpfF4wknRG8+7l7Ofe5eHY5+Ta"
    "08/Fz8rB3dnS5eHa29rT09LL39bKnZOIoIt1pI94emJMVz8pSjUlSDMiTTgqUTwuUkEvUkEvSjUlRC8fSTEgUzwqXUUvZEw2YEouUDoeUTgeUj"
    "ofWj8jYEUpgmQwj3A99fDn7ejf6eXb6eXb2NPK08/F4t7U6eXb3t3W1NPM3tbMpJuSnYhxmYRucV1JUDsnRDMjQS8gSDUpSzgtTT0sTz4tRDMh"
    "QjAfSDMiTTgoVkEtXUg0W0QsTDUcUTgcVDwgUzscWUEifV8siGk25+Lb4t7X3trT3dnS0MzFycW+1tLL3dnS1NHKz8vE18/FmJCGkX9rkH5pZV"
    "NBRTQhQS4iPiwgQjAlRTQoUD8uTDwqPi4cPy8eRTQiSTcmUTwqVkEvUz4oRTAaSTEZSzQbSjQXWUMme10tgmQ0"
    ),
    "close": (
    "SD48S0I/UT4+aFZWZk9Qb1hZfGRZpIuBrJB/tJiIspSNkXRteGJdbFZQcWZWYldGTEI/MCYjHhARMSMlRjg0V0lEYVNPZlhTaFpWWUtGZFdSc2"
    "ZhbF9YZllSZVdSYlRQZ1lUYVNPXlBLX1FMRDo3T0RCSz46VklEZ1FLc11Xmn5xmHxvknZplHhsc1pUX0ZBUkE7RjUvQTcvNi0lQTY2PjQ0NCYn"
    "QTM0VkxEU0pCTUNBS0E+QTs6SUNCRjw8S0FBTD84Sz43U0VBUUM+WEpFVkhDUD47Sjg1TUNDT0REST48T0RCWUZBb11XcFZRZktGZUpFYkhDYE"
    "hCXUQ+fllGfVhFbEYuZD4mdk02f1c/bEYubkkwa0suZ0gqe1Y1hWA/elcvfVozdUwveFAzZEY0RCcURjgxVEY/UkE9RjUxPioqPywsNTApOjUu"
    "TD0+Sjs8UDo1WkQ/XkVBWD87UTg2UDc1UzcoZko7llMspmQ8m1ImkEYamVQpk08jczUXaSwNYikSZy4XvXYw8qtl965N86lJ3pNByn8tomY4dT"
    "gLSTQmTDcpPzMqUkU9ZVJGW0k9UEk3Uks6XU9EU0U7UTs4UTs4YUlBaVFJa01Ja01Ja0U1aEMzekEhekEhbC4aZCYSVB8USxYLNRIaMQ8XLg8Y"
    "LAwWWyYBrXdS35hG25RD5JI+55ZCwHY+l00WZzgmXS4bRDQhfW1aaGBGXlY8LiohJiIZRD0sTUY1XlE9WUw4ZFdDaFtIZUs+ZEo9bD0tZDUlWS"
    "YZUR4RSBwZRhsYPRoXOhcTMRMaLxEYKQ0YJQkTOxEAYTcmj1AZlFYfqV0mtGcwr2AtrF0pdj0hcDcbZ0o3cVRCNi4iKiIXOC8vJx4eODEeWFE9"
    "dGlIV0wqUEk0V1A7ZEY3VzoqVCkeRRoPNA0LOBIQPx4bRiUiTS8sUzUxUjU0XkE/aEtKZ0pJZz0mjGJLkFIpdjgQdTgaZikLaCoQkFI3i1IwbT"
    "QSZjYjXy8cUjwxcVtRim9oel9YW080b2JIXlc7MSoPIR4XJyMcYEM2WDsuQxkQMwkAOhsaTC4tUjc0VDo2YkVBfWBbqYyDwqWbwaeXyrCgpnxf"
    "jWRGml02dzoTZTEiQxABNAwISCAbYjQeXS4YXSkcWicaSi0ee15PfF9QhGdYdWRKYlE3PjcjLSYSGhgUExENMB4XQzApNA0JQhsXXkE9XkE9aU"
    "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"
    "p8vpp8zKyM0rKS3cGe1rqXxamG1LmW07eU2b2ay7OUm4Nle2JIe2JIWEEzRC0fQSomPCYhNyUfNyUfNighPS8oSzUqUz0zWEMzWkU1Z1JBWkU0"
    "UzwqUzwqXUU0b1hGf2ZRjXRfoYFkro1wu5d4u5d4vp9/0rOT3sKfz7OQz7OQ4cWi3cSh1r2a07uar5d2a1I3XkUqUjgsSS8iSC8pQikjOiMfPS"
    "ciPCkiQi8oSjUnV0I0Yk08aFNCaVRDWUQzUTomUjsnWEEvZ1A+fWRRhm1aknNWpIRnxaGDyqaIyKiJ38Cg3sKfzLCN2LyZ5Mil3cSk176ewaiK"
    "mYFiZ002WD4nUjgsTDMmSi8oRSojPCYgPykjPiwiQi8mSjUnV0I0Yk08aVRDaFE/W0QzUzwqUzwqVj4tZEw7gmVQjG9aoYFkq4ptup9+u6B/y6"
    "+P5sqp2r6bw6eE17uY3sKf3cSkvKSDhGxNcVk7aVA4ZEozbFJCd15NVDsuSjAjPiYeQyoiPy0jQi8mSzYoUj0vYUo4a1NCbFA/ZEg3WEEvVz8u"
    "WUIwbldFhGRNoYFrwp59wJt7qY1vsJR2y6+P5cmowqaDooZkup57wqaDs5h3Z0wsaFAxdV0+aE83blQ9gWdSm4Jta1FCTDMjPiYbRi4jRDEoRD"
    "EoSzYoTzosWUQzZ1JBa08+YkY2XkQ0WkEwZEo3dl1KiW1RtJh8yKmEyKmEnX1ilHVaxqeI0bKSlnpXjXFPlHhWjXFPhGlJXkMifmZIpIttZEsw"
    "fGRJoIZvrJJ7fWRTTTQjPyccSC8lSTYtSjcuTTgqTzosWUIwa1NCYkY2YkY2cVhFZUs4Z004d15JmX1dyq6N1ruU0reRtJh3sJR0xqeIrIxtiG"
    "xJg2dEc1c4Z0staU0zb1M4noVpq5J2c1o/qJB1s5mEqZB7iG5eUzopPiYbSC8lTzguUTswUDstUDstW0IxaE8+XUMzX0U1iGxZdlpIa083eF1F"
    "nYJbxauEzLKL17yWyKmC0rSMvp99l3dWjXFRg2dGcFQ6ZUkuXkEpWj0mb1Q6dFk+d15GqI93r5aBqZB7knhoWT8vPyccSTAmUjovVDwxVkEzUz"
    "4wWT8vXkQ0X0UzZkw6kXVgk3diblM4dFk+m39fup59u598wKSB0bON3b6ZrJBtkHRRjXNXhmxQc1ZBZkk0XT8qTzEcUDMiUzYmXkIviGxZnoRv"
    "oYhzlnxsXUMzQigbSjAjVDwxYUk+WEM1TTgqSzEhUjgoZkw6e2FPlnpilnpib1Q4blM3nYFivqKEs5d4s5d40bONxKaBqIlpkHBRlnpeooZriG"
    "tTb1I7XkEsTzEcSy8iTzMmWz8vf2RTlHtmp414kHZkVjwpQyogRi4jWkM1cVpMWEM1STQmSS8fUzopb1ZDjXRhj3VeaVA4YUYobVI0rpBo1LaP"
    "z6+NwKB+y62IyKmEm3xhiGhNjHBUmX1hm39lhWlPWT0qSi4bSTEjUTosYUU1kXVlr5Z+u6GKjXZgSzQeQy0iRjAmd2BSj3dpXUg3SjUlTzUlVz"
    "0tcVhFmX9td15GTTQcXkMic1g3oYJZw6R7waB+tZRzyamIzK2LjXFWhmtPe19EZ0swaUw1aUw1TTQlSC4fSzQmUjstcFdGr5aFxa+SybOWlH1l"
    "SzQbRi8hXUU3k3xrmYJwYUw7TTgnUjgoXkQ0d15JlnxneF9IVDsjXkQeeF84k3E+sI9byKeFwJ99t5l0xaeCmHtkf2JLdVhDXkEsWTwnWTwnTD"
    "UlSDAgSzMoTzYsemBQr5aFtqCEwKmNj3dfUTohX0gxfWZQmIFtkntnXkY1UTooUzonYkk2dFpFjXRfhWxUWD4nYEYghWxFmng4ooFBvJ11vZ52"
    "wKF6y62FvJ2CimtQc1ZFZEY2Wz4sWz4sTTYmSTEhTTcvUDoxZ1A/fWZWgmtSkXphf2lNbVc7iXFZk3xki3Ref2hSW0QzVj4tW0QzYEk3Ykkxg2"
    "lSg2tQWUEmZ0wiiW5Enng4u5ZWvZ51qYphw6V/xaeCyKmC1reQtJN/cFA8XUEwWz8vTTQjTTQjUTguUzswbldGfmdXeGFJd2BIjHZan4ltt6GF"
    "uaKGm4RsgWlRWkMvUDglVD0pVD0pVj0iWUEmWUElVj0he1ssknNDnng2uZNRuppxvZ51vqB7xqiDwaF/upp4m3tslnVmbFA/Wz8vUjgoZ009XU"
    "M2YUg7mYJxrJSEpI1xnYZrr5l8xK6RybOWyLKUtJ6CkHpeSzQgRC0ZRi8bRS4aRi0WSS8YVDwgYEgsiGYzoX9Mp4I/mnUznn5WuppxyKmE0LKM"
    "pol2VDclTS4wbU1QUzotPCIWQigbfmVYYEY3fmVWrZaCuqKPwKmNw62RxrCTxrCTyrSXw62Qp5F0cVs+NR4NNh8PPygYQioaPyYPW0IqgWY9hm"
    "xDl3A3mXM6glsihF4looNbyquDupt2yKmEfF9SQyYZTS8uTzAvUTMsUDEqTS8mWDowbVFBpop6u6KIxq6TybCUvKSIuaKFtZ+CnohrfWdKaVM3"
    "Uz0hTzcmTDUjVz8uVz8uWEImYkwwfWI4kXZMlHE+g2Atgl40mnZMrY1st5h2waF/vp99xKWFvJ19w6eGtZl4vKCCy6+RxamLt5t9w6iF4cak5M"
    "il0LSRzLKTs5h6qI93m4JrlHtklHtkoYhwpYt0m4JtmoFskXphlH1lrZR2sJh6qJBxrZR2spl9r5d7r5d4pItttZ2CnYRpyquLw6SEq490qIxx"
    "tJh9rpJ3tZmCvaGKrpN3vaKGvKSItJt/spd4qY9wpIx0lH1lin1tZ1pKcFtKjXhng2lUfWRPiW9dgmhWgmhTinBbinNainNadmFQdmFQhW5Whm"
    "9XinBZf2ZPc1tKcFlItJh6qY1vqY1zrJB1pIhzpYl0m4RuiXFbcV1Ma1ZFX0k+a1RKb1hCf2hSkHddknpfgW9da1lGdF1JhG1ZgmhRhm1WjXRd"
    "kHZfj3VeinBZjXFaooZvmH9lk3tgp4xwoIVpj3Nbmn5nr5Bzt5h7spd7pYpup4tvtZl9qY90potwoolxoolxqI1ztJl+u6CFvaKIsJh9uqGGt5"
    "t7vaGBuZ6Dspd8m4JroIZvq5J3r5d8rJN1uaCCtJl7qY9wr5NzvKB/vaKCs5h3qIxup4ttq4tsrIxtuZ18tpp6"
    ),
}
_tmpl_cache = {}


def _np():
    import numpy as np
    return np


def _vec(frame):
    """Mittlerer Bildbereich als normierter Vektor - Raender und Texte oben/unten zaehlen nicht."""
    np = _np()
    v = frame[8:56, 4:32].astype(np.float32).reshape(-1)
    v = v - v.mean()
    return v / (float(np.linalg.norm(v)) + 1e-6)


def _template(name):
    if name not in _tmpl_cache:
        np = _np()
        raw = base64.b64decode(_TMPL[name])
        _tmpl_cache[name] = _vec(np.frombuffer(raw, np.uint8).reshape(_TH, _TW, 3))
    return _tmpl_cache[name]


def _run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=clean_env(),
                          stdin=subprocess.DEVNULL)


def _thumbs(ff, path, ss=0.0, dur=None, fps=30):
    np = _np()
    cmd = [ff, "-v", "error", "-ss", f"{max(0.0, ss):.3f}", "-i", path]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-an", "-vf", f"fps={fps},scale={_TW}:{_TH}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    raw = _run(cmd, 240).stdout
    n = len(raw) // (_TW * _TH * 3)
    return np.frombuffer(raw, np.uint8)[: n * _TW * _TH * 3].reshape(n, _TH, _TW, 3)


def _runs(vals, thr, min_len):
    """Startindizes aller Strecken, in denen vals mindestens min_len Werte lang >= thr ist."""
    out, i, n = [], 0, len(vals)
    while i < n:
        if vals[i] >= thr:
            j = i
            while j < n and vals[j] >= thr:
                j += 1
            if j - i >= min_len:
                out.append(i)
            i = j
        else:
            i += 1
    return out


def _end_shot(vecs, at=None, fps=30):
    """Anfang der letzten Einstellung (-> Sekunde, Vergleichsbild), wenn sie nach einem Jumpscare aussieht:
    0,6 bis 8 s lang und - wenn bekannt - nahe der gemerkten Stelle. Sonst None."""
    n = len(vecs)
    if n < fps:
        return None
    ref = vecs[max(0, n - 4)]                 # kurz vor Schluss - das allerletzte Bild ist manchmal schwarz
    j, miss = n - 1, 0
    for i in range(n - 1, -1, -1):
        if float(vecs[i] @ ref) >= 0.5:
            j, miss = i, 0
        else:
            miss += 1
            if miss > 3:                      # kurze Wackler (Evan bewegt sich) zaehlen nicht als Schnitt
                break
    seg = (n - j) / fps
    cut = j / fps
    if j == 0 or seg < 0.6 or seg > 8.0:
        return None
    if at is not None and not (at - 1.0 <= cut <= at + 2.0):
        return None
    tail = sorted(float(v @ ref) for v in vecs[j:n - 4])
    typical = tail[len(tail) // 2] if tail else 0.8
    return cut, ref, typical


def moment(path, at=None, duration=None):
    """Wann ist der Jumpscare? -> {"cut": Sekunde, "how": "evan"|"end"|"close"|"red"|"guess"}.
    cut = Schnitt aufs Evan-Bild: der Clown war gerade voll im Bild, gleich kommt "are you okay?"."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise JumpscareError("ffmpeg fehlt")
    np = _np()
    frames = _thumbs(ff, path, 0.0, None, 30)
    if not len(frames):
        raise JumpscareError("Video nicht lesbar")
    ev, cl = _template("evan"), _template("close")
    vecs = [_vec(f) for f in frames]
    ce = np.array([float(v @ ev) for v in vecs])
    starts = _runs(ce, 0.55, 6)
    if starts:
        # mehrere Treffer: der, der am besten zur bekannten Stelle passt
        i = min(starts, key=lambda s: abs(s / 30 - (at + 0.2)) if at is not None else s)
        coarse = i / 30
        fine = _thumbs(ff, path, max(0.0, coarse - 0.15), 0.35, 60)
        cut = coarse
        for k, f in enumerate(fine):
            if float(_vec(f) @ ev) >= 0.55:
                cut = max(0.0, coarse - 0.15) + k / 60
                break
        return {"cut": round(cut, 3), "how": "evan"}
    # Manche Clown-Videos enden mit einem anderen Bild (zwei Leute, ein anderer Clown) - das steht aber auch bis zum
    # Ende: der Schnitt ist der Anfang dieser letzten Einstellung.
    hit = _end_shot(vecs, at)
    if hit is not None:
        coarse, ref, typical = hit
        base = max(0.0, coarse - 0.2)
        c = [float(_vec(f) @ ref) for f in _thumbs(ff, path, base, 0.5, 60)]
        cut = coarse
        # das erste Bild der letzten Einstellung: drei Bilder in Folge so aehnlich wie die Einstellung sonst
        # (das allererste ist oft noch ein Uebergangsbild)
        for th in (min(0.7, 0.85 * typical), 0.5):
            k = next((i for i in range(len(c) - 2) if min(c[i:i + 3]) >= th), None)
            if k is not None:
                cut = base + k / 60
                break
        return {"cut": round(cut, 3), "how": "end"}
    cc = np.array([float(v @ cl) for v in vecs])
    lo = 0 if at is None else max(0, int((at - 2.0) * 30))
    hi = len(cc) if at is None else min(len(cc), int((at + 2.0) * 30) + 1)
    if hi > lo:
        j = lo + int(np.argmax(cc[lo:hi]))
        if cc[j] >= 0.6:
            return {"cut": round(j / 30 + 0.06, 3), "how": "close"}
    # Rote Augen: Anstieg der roten Pixel nahe der bekannten Stelle
    red = []
    for f in frames:
        r, g, b = f[..., 0].astype(np.int16), f[..., 1].astype(np.int16), f[..., 2].astype(np.int16)
        red.append(int(((r >= 170) & (g <= 95) & (b <= 95) & ((r - g) >= 100)).sum()))
    if at is not None:
        for i in range(max(3, int((at - 1.5) * 30)), min(len(red) - 3, int((at + 1.5) * 30))):
            if red[i] >= 4 and red[i] - red[i - 3] >= 3 and min(red[i:i + 3]) >= 3:
                return {"cut": round(i / 30 + 0.1, 3), "how": "red"}
        return {"cut": round(at + 0.2, 3), "how": "guess"}
    raise JumpscareError("Kein Jumpscare gefunden")


# ------------------------------------------------------------------ Reaktionen aus der Facecam-Sammlung
def _f(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _reaction(it, js, guessed=False):
    path = it.get("path")
    if not path or not os.path.isfile(path):
        return None
    dur = _f(it.get("dur"), 0.0)
    w, h = int(it.get("w") or 0), int(it.get("h") or 0)
    if dur <= 0 or not w or not h:
        pr = finish.probe(path)
        dur = dur if dur > 0 else _f(pr.get("duration"), 0.0)
        w, h = w or int(pr.get("w") or 0), h or int(pr.get("h") or 0)
    schrei = _f(js.get("schrei"), None)
    if schrei is None or dur <= 0 or not w or not h or schrei >= dur - 0.2:
        return None
    ab = min(max(0.0, _f(js.get("ab"), 0.0)), max(0.0, schrei - 0.5))
    ende = min(dur, _f(js.get("ende"), schrei + TAIL_MAX))
    ruhig = js.get("ruhig") if isinstance(js.get("ruhig"), (list, tuple)) and len(js.get("ruhig")) == 2 else None
    calm_end = _f(ruhig[1], ab + 3.0) if ruhig else ab + 6.0
    calm_end = min(calm_end, schrei - 0.15)
    if calm_end - ab < 0.5:
        calm_end = min(schrei - 0.1, ab + 0.5)
    return {"id": it["id"], "path": path, "name": it.get("name") or os.path.splitext(os.path.basename(path))[0],
            "thumb": it.get("thumb"), "w": w, "h": h, "dur": dur, "schrei": schrei,
            "ton_ab": min(schrei, max(ab, _f(js.get("ton_ab"), schrei - 0.05))),
            "zucken": _f(js.get("zucken"), schrei + 0.25), "ab": ab, "ende": max(schrei + 0.4, ende),
            "calm_end": calm_end, "lead": schrei - ab, "guessed": guessed, "stars": int(_f(it.get("stars"), 2)),
            "clown_ton": bool(js.get("clown_ton"))}


def reactions(lib_items):
    """Jumpscare-Reaktionen aus der Facecam-Sammlung. Ohne Angaben: Schreck-Clips mit Hoehepunkt (Schrei geschaetzt)."""
    out = []
    for it in lib_items or []:
        js = it.get("jumpscare")
        if isinstance(js, dict) and "schrei" in js:
            r = _reaction(it, js)
            if r:
                out.append(r)
    if not out:
        for it in lib_items or []:
            if it.get("cat") == "schreck" and it.get("peak") is not None:
                pk = float(it["peak"])
                r = _reaction(it, {"schrei": max(0.3, pk - 0.25), "zucken": pk, "ton_ab": max(0.0, pk - 0.4)}, True)
                if r:
                    out.append(r)
    return out


# ------------------------------------------------------------------ Plan: welche Reaktion, wo geschnitten
def plan(memes_in, reacts, pick=None, start=0):
    """memes_in: [{"path", "cut", ...}] -> (Abschnitte, naechster Start fuers Abwechseln).
    Jedes Meme bekommt eine Reaktion: die gewaehlte, sonst die guenstigste - moeglichst ohne Ping-Pong-Vorlauf (und wenn,
    dann mit einem langen ruhigen Stueck statt einem kurzen, das oft hin und her laeuft), die besten Reaktionen zuerst,
    reihum, und in einem Video moeglichst keine doppelt. Die Reihenfolge der Memes bleibt.
    Gewartet wird nur im ruhigen Stueck ab..calm_end ("ruhig" in der Facecam-Sammlung) - dort redet er nicht."""
    if not reacts:
        raise JumpscareError("keine Reaktion")
    top = max(x["stars"] for x in reacts)
    best = [x for x in reacts if x["stars"] >= top]           # die besten wechseln sich ab, der Rest springt ein
    n = len(best)
    start = start % n
    order = [best[(start + k) % n] for k in range(n)] + [x for x in reacts if x["stars"] < top]
    rank = {x["id"]: i for i, x in enumerate(order)}
    chosen = next((x for x in reacts if x["id"] == pick), None) if pick else None
    needs = [max(0.6, float(m["cut"]) - SCREAM_BEFORE_CUT) for m in memes_in]   # Schrei der Reaktion im Abschnitt
    assign, used = {}, set()
    for i in sorted(range(len(memes_in)), key=lambda k: -needs[k]):              # die laengsten Memes zuerst
        if chosen:
            assign[i] = chosen
            continue
        pool = order
        if memes_in[i].get("clown") is False:                     # Spinne & Co.: kein Clown im Ton der Reaktion
            pool = [x for x in order if not x.get("clown_ton")] or order

        def cost(x, need=needs[i]):
            fill = max(0.0, need - x["lead"])
            calm = max(0.5, x["calm_end"] - x["ab"])
            turns = fill / calm                                   # wie oft das ruhige Stueck durchlaufen wird
            # doppelt in einem Video ist besser als ein kurzes Stueck oft hin und her (das sieht man) - reicht das
            # ruhige Material fuers Warten gar nicht, kommt die Reaktion nur, wenn es keine andere gibt
            return (0.5 * fill + 0.3 * max(0.0, turns - 1.0) + 3.0 * (top - x["stars"]) + 1.5 * rank[x["id"]]
                    + (12.0 if x["id"] in used else 0.0) + (25.0 if fill > 0.3 and fill > 2.0 * calm else 0.0))
        r = min(pool, key=cost)
        used.add(r["id"])
        assign[i] = r
    segs = []
    for i, m in enumerate(memes_in):
        r, s_out = assign[i], needs[i]
        d = s_out + (r["ende"] - r["schrei"])
        fs = r["schrei"] - s_out                                  # Clip-Zeit am Abschnittsanfang
        segs.append({"meme": m, "react": r, "d": round(d, 3), "scream_at": round(s_out, 3),
                     "switch_at": round(s_out - (r["schrei"] - r["ton_ab"]), 3),
                     "fc_from": round(max(fs, r["ab"]), 3), "filler": round(max(0.0, r["ab"] - fs), 3)})
    return segs, (start + 1) % n


# ------------------------------------------------------------------ Bild-Bausteine
def _even(x):
    return max(2, int(round(x / 2.0)) * 2)


def _cover(w, h, tw, th, top=0.5):
    """scale+crop, das (w x h) randlos auf (tw x th) bringt; top = welcher Anteil des Ueberstands oben wegfaellt."""
    sc = max(tw / float(w), th / float(h))
    sw, sh = max(tw, _even(w * sc)), max(th, _even(h * sc))
    x = (sw - tw) // 2
    y = int(round((sh - th) * top)) if sh > th else 0
    f = []
    if (sw, sh) != (w, h):
        f.append(f"scale={sw}:{sh}:flags=lanczos")
    if (sw, sh) != (tw, th):
        f.append(f"crop={tw}:{th}:{x}:{y}")
    return f


def _meme_filter(w, h):
    # 9:16-Meme: oben MEME_TOP der Bildhoehe weg - als Anteil am Ueberstand ausgedrueckt
    sc = max(W / float(w), MEME_H / float(h))
    over = max(1.0, h * sc - MEME_H)
    top = min(1.0, max(0.0, (MEME_TOP * h * sc) / over))
    return _cover(w, h, W, MEME_H, top)


def _cam_filter(w, h):
    return _cover(w, h, W, CAM_H, 0.5)


INTER = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", "-g", "60"]


def _ff(ff, args, timeout=600):
    r = _run([ff, "-hide_banner", "-v", "error", "-y"] + [str(a) for a in args], timeout)
    if r.returncode != 0:
        raise JumpscareError((r.stderr or b"").decode("utf-8", "replace").strip()[-400:] or "ffmpeg")
    return r


WALK_MAX = 2.5        # so viel vom ruhigen Stueck nimmt das Warten hoechstens (der Rest liegt meist weit weg)
WALK_MIN_RUN = 0.35   # so lange laeuft er mindestens in eine Richtung
WALK_HOLD = 2         # Bilder Stillstand an einer Wende (wirkt wie ein natuerliches Innehalten)


def _walk(n_frames, n_src, seed):
    """Bildfolge (Indizes 0..n_src-1) fuer n_frames Bilder Warten, die mit ..., 2, 1 endet - danach laeuft der Clip ab
    Bild 0 vorwaerts weiter. Vor und zurueck mit wechselnden Laengen und kurzen Haltepunkten statt fester Schleife."""
    rnd = random.Random(seed)
    if n_src < 3:
        return [0] * n_frames
    out, cur, step, run = [0] * WALK_HOLD, 1, 1, 0   # rueckwaerts gebaut: Halt bei Bild 0, dann weg - am Ende umgedreht
    min_run = max(2, int(WALK_MIN_RUN * FPS))
    while len(out) < n_frames:
        out.append(cur)
        run += 1
        nxt = cur + step
        at_edge = nxt < 0 or nxt >= n_src
        # Wende: am Rand immer, sonst mit wachsender Wahrscheinlichkeit, je laenger er schon in eine Richtung laeuft
        turn = at_edge or (run >= min_run and rnd.random() < 0.012 * (run - min_run + 1))
        if turn:
            for _ in range(WALK_HOLD):
                if len(out) < n_frames:
                    out.append(cur)
            step, run = -step, 0
            nxt = cur + step
            if nxt < 0 or nxt >= n_src:
                nxt = cur
        cur = nxt
    return out[:n_frames][::-1]


def _filler(ff, r, need, tmp, tag):
    """need Sekunden vor dem Clip-Start r["ab"]: er wartet im ruhigen Stueck ab ab (vor und zurueck mit wechselnden
    Laengen und kurzen Haltepunkten) und kommt genau bei ab an - dann laeuft der Clip vorwaerts weiter."""
    a = r["ab"]
    L = max(0.5, min(r["calm_end"] - a, WALK_MAX))
    vf = ",".join(_cam_filter(r["w"], r["h"]) + [f"fps={FPS}", "setsar=1", "format=yuv420p"])
    src = os.path.join(tmp, f"{tag}_calm.mkv")
    _ff(ff, ["-ss", f"{a:.3f}", "-t", f"{L:.3f}", "-i", r["path"], "-an", "-vf", vf, *INTER, src])
    n_frames = max(1, int(round(need * FPS)))
    # das ruhige Stueck als Bilder (in Haeppchen gepackt, damit es nicht zu viel Speicher braucht)
    r_dec = subprocess.run([ff, "-hide_banner", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           capture_output=True, creationflags=NO_WINDOW, env=clean_env(), timeout=300)
    fsize = W * CAM_H * 3 // 2
    raw = r_dec.stdout
    n_src = len(raw) // fsize
    if r_dec.returncode != 0 or n_src < 1:
        raise JumpscareError("ruhiges Stueck nicht lesbar")
    seed = int(round(need * 1000)) * 31 + sum(ord(c) for c in str(r.get("id")))
    seq = _walk(n_frames, n_src, seed)
    out = os.path.join(tmp, f"{tag}_filler.mkv")
    proc = subprocess.Popen([ff, "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p",
                             "-s", f"{W}x{CAM_H}", "-r", str(FPS), "-i", "-", "-an", *INTER, out],
                            stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, env=clean_env())
    try:
        mv = memoryview(raw)
        for k in seq:
            proc.stdin.write(mv[k * fsize:(k + 1) * fsize])
    finally:
        try:
            proc.stdin.close()
        except OSError:
            pass
        proc.wait()
    if proc.returncode != 0 or not os.path.isfile(out):
        raise JumpscareError("Warten konnte nicht geschrieben werden")
    return out


def _cam_track(ff, s, tmp, tag, cancelled=None):
    """Facecam fuer einen Abschnitt als fertige Spur: s["filler"] Sekunden Warten, dann ab s["fc_from"] das Echte bis
    zum Ende der Reaktion (zuschauen.plan_warten / write_track)."""
    from . import zuschauen
    r = s["react"]
    vf = ",".join(_cam_filter(r["w"], r["h"])) or "null"
    pool = [(r["ab"], r["calm_end"])] if r["calm_end"] - r["ab"] >= 0.3 else []
    pl = zuschauen.plan_warten(ff, {"path": r["path"], "w": r["w"], "h": r["h"], "id": r["id"]}, s["fc_from"],
                               r["ende"] + 0.15, r["schrei"] - 0.35, s["filler"], vf, pool, seed=f"{tag}{r['id']}")
    if pl["missing"] > 0.3:
        raise JumpscareError("zu wenig ruhiges Material")
    out = os.path.join(tmp, f"{tag}_cam.mkv")
    zuschauen.write_track(ff, r["path"], pl["parts"], out, vf, W, CAM_H, FPS, INTER, cancelled, xf=pl["xf"],
                          src_dur=r.get("dur") or None)
    s["cam_plan"] = pl
    return out


# ------------------------------------------------------------------ Rendern
def _encoder(allow_hw):
    name, args = tools.video_encoder(allow_hw)
    if name == "libx264":
        args = list(args)
        if "-crf" in args:
            args[args.index("-crf") + 1] = "16"          # wird in After Effects noch einmal neu gerechnet
    return name, args


def render(segs, out_path, progress=None, cancelled=None, allow_hw=True):
    """Alle Abschnitte hintereinander als ein 1080x1920-Video (60 fps, H.264, AAC 48 kHz)."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise JumpscareError("ffmpeg fehlt")
    prog = progress or (lambda p, label=None: None)
    tmp = tempfile.mkdtemp(prefix="snipload_js_")
    try:
        fill, cams = {}, {}
        for k, s in enumerate(segs):
            r = s["react"]
            prog(0.02, "Vorlauf")
            # Facecam-Spur: Warten (aus ruhigen Stuecken, ohne Sprung und ohne Schleife) + das Echte bis zum Ende.
            # Ist im echten Vorlauf ein Sprung-Schnitt, faengt das Echte danach an - so sieht man nie einen Ruck.
            try:
                cams[k] = _cam_track(ff, s, tmp, f"s{k}", cancelled)
            except Exception:  # noqa - wie frueher (vor und zurueck im ruhigen Stueck)
                cams[k] = None
                if s["filler"] > 0.02:
                    fill[k] = _filler(ff, r, s["filler"], tmp, f"s{k}")
            if cancelled and cancelled():
                raise JumpscareError("abgebrochen")
        args, graph, outs, n_in = [], [], [], 0
        for k, s in enumerate(segs):
            m, r, d = s["meme"], s["react"], s["d"]
            mp = finish.probe(m["path"])
            mw, mh = int(mp.get("w") or 1080), int(mp.get("h") or 1920)
            mdur = _f(mp.get("duration"), d) or d
            args += ["-t", f"{min(mdur, d + 0.2):.3f}", "-i", m["path"]]
            im = n_in
            n_in += 1
            fc_len = r["ende"] - s["fc_from"] + 0.15
            args += ["-ss", f"{s['fc_from']:.3f}", "-t", f"{fc_len:.3f}", "-i", r["path"]]
            ic = n_in
            n_in += 1
            iff = itr = None
            if cams.get(k):
                args += ["-i", cams[k]]
                itr = n_in
                n_in += 1
            elif k in fill:
                args += ["-i", fill[k]]
                iff = n_in
                n_in += 1
            rp = finish.probe(r["path"])
            # Meme unten
            vf = _meme_filter(mw, mh) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if mdur < d + 0.05:
                vf.append(f"tpad=stop_mode=clone:stop_duration={d - mdur + 0.3:.3f}")
            vf += [f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]
            graph.append(f"[{im}:v]" + ",".join(vf) + f"[mv{k}]")
            # Facecam oben (mit Ping-Pong-Vorlauf, wenn noetig)
            cf = _cam_filter(r["w"], r["h"]) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if itr is not None:                                   # fertige Spur (Warten + Echtes)
                graph.append(f"[{itr}:v]fps={FPS},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,"
                             f"trim=duration={d:.3f},setpts=PTS-STARTPTS[cv{k}]")
            elif iff is not None:
                graph.append(f"[{ic}:v]" + ",".join(cf) + f"[cc{k}]")
                graph.append(f"[{iff}:v]fps={FPS},setsar=1,format=yuv420p[cf{k}]")
                graph.append(f"[cf{k}][cc{k}]concat=n=2:v=1:a=0,trim=duration={d:.3f},setpts=PTS-STARTPTS[cv{k}]")
            else:
                graph.append(f"[{ic}:v]" + ",".join(cf + [f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]) + f"[cv{k}]")
            graph.append(f"[cv{k}][mv{k}]vstack=inputs=2,setsar=1,format=yuv420p[v{k}]")
            # Ton: Meme bis kurz vor den Schrei, dann der Original-Ton der Reaktion
            af = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
            sw = min(d, max(0.05, s["switch_at"]))
            if not rp.get("audio"):
                sw = d
            if mp.get("audio"):
                graph.append(f"[{im}:a]{af},apad,atrim=duration={sw:.3f},asetpts=PTS-STARTPTS,"
                             f"afade=t=out:st={max(0.0, sw - FADE_OUT):.3f}:d={FADE_OUT}[ma{k}]")
            else:
                graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={sw:.3f},{af}[ma{k}]")
            if sw < d - 0.01:
                a0 = max(0.0, r["ton_ab"] - s["fc_from"])
                graph.append(f"[{ic}:a]{af},atrim=start={a0:.3f},asetpts=PTS-STARTPTS,apad,"
                             f"atrim=duration={d - sw:.3f},afade=t=in:d={FADE_IN}[fa{k}]")
                graph.append(f"[ma{k}][fa{k}]concat=n=2:v=0:a=1[a{k}]")
            else:
                graph.append(f"[ma{k}]anull[a{k}]")
            outs.append(f"[v{k}][a{k}]")
        graph.append("".join(outs) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
        total = sum(s["d"] for s in segs)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
        part = out_path + ".part.mp4"
        last_err = ""
        for hw in ([True, False] if allow_hw else [False]):
            name, venc = _encoder(hw)
            cmd = [ff, "-hide_banner", "-v", "error", "-y", *args, "-filter_complex", ";".join(graph),
                   "-map", "[v]", "-map", "[a]", *venc, "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", part]
            err_path = os.path.join(tmp, "ffmpeg_err.txt")
            with open(err_path, "wb") as err:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL,
                                        creationflags=NO_WINDOW, env=clean_env())
                try:
                    for line in proc.stdout:
                        line = line.decode("utf-8", "replace").strip()
                        if line.startswith(("out_time_us=", "out_time_ms=")) and total:
                            try:
                                sec = int(line.split("=", 1)[1]) / 1e6
                                prog(0.05 + 0.93 * min(1.0, sec / total))
                            except ValueError:
                                pass
                        if cancelled and cancelled():
                            proc.kill()
                            break
                    proc.wait()
                finally:
                    if proc.poll() is None:
                        proc.kill()
            if cancelled and cancelled():
                raise JumpscareError("abgebrochen")
            if proc.returncode == 0 and os.path.isfile(part) and os.path.getsize(part) > 1000:
                os.replace(part, out_path)
                prog(1.0)
                return {"file": out_path, "duration": round(total, 2), "encoder": name}
            try:
                with open(err_path, "rb") as f:
                    last_err = f.read().decode("utf-8", "replace").strip()[-600:]
            except OSError:
                pass
            if name == "libx264":
                break
        raise JumpscareError(last_err or "ffmpeg")
    finally:
        try:
            if os.path.isfile(out_path + ".part.mp4"):
                os.remove(out_path + ".part.mp4")
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)


def out_name(memes_in):
    """"Clown 07 - fertig" bzw. "Clown 07 + 12 + 33 - fertig" (Dateiname ohne Endung)."""
    labels = [m.get("label") or os.path.splitext(os.path.basename(m["path"]))[0] for m in memes_in]
    if len(labels) == 1:
        name = labels[0]
    else:
        first = labels[0]
        pre = first.rsplit(" ", 1)[0] if " " in first else first
        rest = [lb[len(pre):].strip() if lb.startswith(pre + " ") else lb for lb in labels[1:]]
        name = first + " + " + " + ".join(rest)
    return safe_filename(name + " - fertig", 120)


def unique_path(folder, base, ext=".mp4"):
    p = os.path.join(folder, base + ext)
    k = 2
    while os.path.exists(p):
        p = os.path.join(folder, f"{base} ({k}){ext}")
        k += 1
    return p
