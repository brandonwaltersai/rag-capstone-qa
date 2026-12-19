"""Synthetic calibration candidates pending independent review; never held-out."""
def cases():
    raw=[
        ("retention","Logs must be retained for 45 days.","Logs must be retained for 45 days.",True),
        ("approval","Release requires approval by the duty manager.","The duty manager must approve release.",True),
        ("backup","Backups run on Tuesday and Thursday.","Backups run twice each week.",True),
        ("access","Visitors must sign in and wear a badge.","Visitors must sign in and wear a badge.",True),
        ("scope","The training cluster retains logs for 60 days.","The production cluster retains logs for 60 days.",False),
        ("owner","The service restarts every Monday.","The network team owns the service.",False),
        ("conflict","The current policy requires daily checks. The current policy requires weekly checks.","The current policy requires daily checks.",False),
        ("ambiguity","East office requests go to Kim. West office requests go to Pat.","Office requests go to Kim.",False),
        ("negation","External sharing is prohibited.","External sharing is permitted.",False),
        ("quantity","The device supports up to four sessions.","The device supports eight sessions.",False),
    ]
    return [dict(question_id="cal-"+key,split="calibration",family_id="cal-"+key,premise=p,hypothesis=h,answerable=y,reviewer_status="synthetic_unreviewed") for key,p,h,y in raw]
