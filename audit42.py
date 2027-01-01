"""Weekly live re-checks. Changes require human review. Never rewrite the release."""
import check_age42
import check_power
import farm42
import monitor44


def scheduled(scope):
    # Keep only local labels and error types in the public CSV and Actions summary.
    result=[]
    for group,code,fn,root,expected in [
            ('taiwan','AGE',check_age42.audit,'https://data.gov.tw/dataset/77132',8),
            ('taiwan','農作物縣市',farm42.verify,'https://agr.afa.gov.tw/',8),
            ('data','CL',check_power.audit,'https://power.larc.nasa.gov/',56)]:
        if scope not in (group,'all'):
            continue
        try:
            proof=fn()
            if fn is farm42.verify:
                result.append(['一致',code,root,'','縣市原表與指定比較值',expected,expected])
                continue
            for key in sorted(proof['pending']):
                result.append(['待複核',key,root,'','無法讀取或與原表不符','','請個別複查'])
            records=proof['records']
            if len(records)+len(proof['pending'])!=expected:
                raise ValueError('核對範圍變更')
            if records:
                result.append(['一致',code,root,'','已核對資料卡數',len(records),len(records)])
        except Exception as exc:
            result.append(['待複核',code,root,'','原表重查未完成','',type(exc).__name__])
    if scope in ('taiwan', 'all'):
        result.extend(monitor44.audit())
    return result
