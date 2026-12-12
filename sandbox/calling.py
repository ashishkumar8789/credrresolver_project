from sandbox.collection import can_call_customer

def call_customer(customer_id, local_hour):
    if not can_call_customer(local_hour): return {"ok":False,"reason":"Company policy prohibits customer calls after 7 PM and before 8 AM."}
    return {"ok":True,"customer_id":customer_id,"message":"Call initiated in demo mode."}
