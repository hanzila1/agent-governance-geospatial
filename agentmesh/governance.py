import json
import functools
import re
import datetime

try:
    from shapely.geometry import box
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

class GovernanceDenied(Exception):
    pass

class QuotaExceeded(GovernanceDenied):
    pass

# Simple in-memory state tracking for quota limits (in a real app, use Redis/DB)
_QUOTA_STATE = {}

def get_today_str():
    return datetime.datetime.now().strftime("%Y-%m-%d")

def _check_bbox_intersection(req_bbox, restricted_bbox):
    """
    Check if requested bounding box intersects with restricted bounding box.
    Expects formats like [min_lon, min_lat, max_lon, max_lat]
    """
    if len(req_bbox) != 4 or len(restricted_bbox) != 4:
        return False
        
    if SHAPELY_AVAILABLE:
        req_geom = box(*req_bbox)
        rest_geom = box(*restricted_bbox)
        return req_geom.intersects(rest_geom)
    else:
        # Fallback AABB intersection check
        return not (req_bbox[2] < restricted_bbox[0] or 
                    req_bbox[0] > restricted_bbox[2] or 
                    req_bbox[3] < restricted_bbox[1] or 
                    req_bbox[1] > restricted_bbox[3])

def _apply_redaction(result, redaction_config):
    """
    Applies redaction rules to the result.
    If the result is a dict, it will redact the specified fields.
    """
    if not isinstance(result, dict) or not redaction_config:
        return result
        
    redacted = result.copy()
    fields = redaction_config.get("fields", [])
    mask = redaction_config.get("mask", "[REDACTED]")
    
    for field in fields:
        if field in redacted:
            redacted[field] = mask
    
    redacted["_governance"] = "Data was redacted per policy."
    return redacted

def evaluate_policy(kwargs, policy_file):
    with open(policy_file, 'r') as f:
        policy = json.load(f)
    
    # Environment variables for eval() conditions
    eval_env = kwargs.copy()
    eval_env["intersects_restricted"] = _check_bbox_intersection
    
    redaction_rule = None

    for rule in policy.get('rules', []):
        condition = rule.get('condition', 'False')
        
        try:
            is_match = eval(condition, {"__builtins__": {}}, eval_env)
        except Exception:
            is_match = False

        if is_match:
            action = rule.get('action')
            
            if action == 'deny':
                raise GovernanceDenied(f"Action denied by policy rule '{rule['name']}': {rule.get('description', '')}")
            
            elif action == 'require_approval':
                approvers = ", ".join(rule.get('approvers', []))
                raise GovernanceDenied(f"Action requires human approval by [{approvers}]. Rule: {rule['name']}")
                
            elif action == 'quota':
                # Track daily quota
                limit = rule.get('daily_limit', 0)
                action_name = kwargs.get('action', 'unknown')
                key = f"{action_name}_{get_today_str()}"
                
                current_usage = _QUOTA_STATE.get(key, 0)
                if current_usage >= limit:
                    raise QuotaExceeded(f"Daily quota ({limit}) exceeded for rule '{rule['name']}'.")
                
                _QUOTA_STATE[key] = current_usage + 1
                
            elif action == 'redact':
                # Save the redaction rule to apply after the function executes
                redaction_rule = rule.get('redact_config')
                
    return redaction_rule

def govern(func=None, policy=None):
    if func is None:
        return functools.partial(govern, policy=policy)
        
    @functools.wraps(func)
    def wrapper(**kwargs):
        # Evaluate policy before running
        redaction_config = evaluate_policy(kwargs, policy)
        
        # If no exception raised, run the function
        result = func(**kwargs)
        
        # Apply redaction if a redaction rule was triggered
        if redaction_config:
            result = _apply_redaction(result, redaction_config)
            
        return result
    return wrapper
