"""Trusted regression tests; never generated or edited by the model."""
import random
from replica_sdk_policy import trace_paths

def visible():
    return [
        (["/sdk_bundle/gp/gamepush.js"],[],True),
        ([],["/sdk_bundle/gp/gamepush.js"],True),
        ([],["/crazygames-sdk-v3.js"],True),
        (["/crazygames-sdk-v2.js"],[],True),
        ([],["/assets/game.js"],False),
        ([],[],False),
        (["/images/foo.png"],["/asset/game.js"],False),
        (["/asset/game.js"],["/sdk_bundle/gp/gamepush.js"],True),
    ]

def holdout():
    rng=random.Random(71339)
    paths=["/assets/main.js","/local-mirror/sdk_bundle/gp/gamepush.js",
           "/crazygames-sdk-v3.js","/sprite.png","/data.js",
           "/sub/sdk_bundle/x.js","/some/other-sdk.js","/crazygames-sdk-v2.js"]
    rows=[]
    for _ in range(160):
        failed=[rng.choice(paths) for _ in range(rng.randrange(0,7))]
        errors=[rng.choice(paths) for _ in range(rng.randrange(0,7))]
        expected=any("/crazygames-sdk-v" in s or "/sdk_bundle/" in s for s in failed+errors)
        rows.append((failed,errors,expected))
    return rows

def trace_cases():
    # HTTP 404 case reflects an observed Domino Duel failure type, not a replay.
    return [
        ({"requests":[{"url":"http://127.0.0.1:8000/sdk_bundle/gp/gamepush.js","status":404}]},"SDK_DEPENDENCY"),
        ({"requests":[{"url":"https://sdk.crazygames.com/crazygames-sdk-v3.js","status":503}]},"SDK_DEPENDENCY"),
        ({"failed_requests":[{"url":"https://sdk.crazygames.com/crazygames-sdk-v2.js"}]},"SDK_DEPENDENCY"),
        ({"requests":[{"url":"http://127.0.0.1:8000/sdk_bundle/gp/gamepush.js","status":200}]},"UNKNOWN"),
        ({"requests":[{"url":"https://example.invalid/a.png?x=/sdk_bundle/gp/gamepush.js","status":404}]},"UNKNOWN"),
        ({"failed_requests":None,"requests":[None,{"url":42,"status":404}]},"UNKNOWN"),
        ({"error_type":"TimeoutError","error_detail":"canvas.screenshot timeout"},"CAPTURE_FAILURE"),
        ({"captures":[{}],"inputs":[]},"NO_VERIFIED_INPUT"),
        ({"wordwipe_menu":{"status":"MENU_GUARD_NOT_MATCHED"}},"STATE_GUARD"),
    ]

def failures(fn,cases):
    out=[]
    for failed,errors,expected in cases:
        try:actual=fn(failed,errors)
        except Exception as e:actual=type(e).__name__
        if actual is not expected:out.append({"failed_paths":failed,"http_error_paths":errors,"expected":expected,"actual":actual})
    return out

def regression(fn):
    from replica_autofix import classify_trace
    rows=failures(fn,visible()+holdout())
    for doc,expected in trace_cases():
        actual=classify_trace(doc,sdk_policy=fn)
        if actual!=expected:rows.append({"trace_case":doc,"expected":expected,"actual":actual})
    return rows
