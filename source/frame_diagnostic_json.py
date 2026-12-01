"""Strict JSON for measured diagnostics; nonfinite scalars are explicit evidence.

No component/row/face is removed, and no nonfinite value becomes a coordinate.
This serializer supplies no numerical or geometric acceptance tolerance.
"""
import json,math
from pathlib import Path

def diagnostic_payload(value):
    if not isinstance(value,dict):raise TypeError('Diagnostic top-level mapping required')
    reserved={'_diagnostic_representation','_nonfinite_diagnostic_scalars'}
    if reserved.intersection(value):raise ValueError('Reserved diagnostic metadata key')
    located=[]
    def visit(x,path):
        if isinstance(x,float)and not math.isfinite(x):
            tag=dict(status='NONFINITE_DIAGNOSTIC_SCALAR_NOT_A_GEOMETRIC_COORDINATE',represented_value=repr(x))
            located.append(dict(json_pointer=path,**tag));return tag
        if isinstance(x,dict):return{k:visit(v,path+'/'+str(k).replace('~','~0').replace('/','~1'))for k,v in x.items()}
        if isinstance(x,(list,tuple)):return[visit(v,path+'/'+str(i))for i,v in enumerate(x)]
        return x
    result=visit(value,'');result['_diagnostic_representation']='NONFINITE_SCALARS_EXPLICITLY_TAGGED_NO_COMPONENTS_DROPPED'if located else'FINITE_JSON_DIAGNOSTIC'
    result['_nonfinite_diagnostic_scalars']=located;return result

def write_diagnostic_json(path,value):
    """Atomic strict JSON; original finite values and all structure retained."""
    path=Path(path);tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(diagnostic_payload(value),indent=2,allow_nan=False)+'\n');tmp.replace(path)
