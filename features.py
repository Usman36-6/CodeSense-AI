"""Extra clue for the model: does Python itself manage to read the code?"""
import warnings

def add_hints(codes):
    out = []
    for code in codes:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                compile(code, "<student>", "exec")  # checks only, does NOT run it
            hint = "HINT_READS_OK"
        except (SyntaxError, ValueError) as e:  # IndentationError is a SyntaxError
            hint = "HINT_" + type(e).__name__
        out.append(hint + "\n" + code)
    return out