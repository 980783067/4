"""近似太阳位置：UTC、经纬度、平太阳时修正；不含大气折射。"""
import math,datetime
def position(utc,latitude,longitude):
 if utc.tzinfo is None:raise ValueError('必须含时区')
 if not -90<=latitude<=90 or not -180<=longitude<=180:raise ValueError('经纬度越界')
 t=utc.astimezone(datetime.timezone.utc);day=t.timetuple().tm_yday;hour=t.hour+t.minute/60+t.second/3600
 gamma=2*math.pi/(366 if __import__('calendar').isleap(t.year) else 365)*(day-1+(hour-12)/24)
 eq=229.18*(.000075+.001868*math.cos(gamma)-.032077*math.sin(gamma)-.014615*math.cos(2*gamma)-.040849*math.sin(2*gamma))
 dec=.006918-.399912*math.cos(gamma)+.070257*math.sin(gamma)-.006758*math.cos(2*gamma)+.000907*math.sin(2*gamma)-.002697*math.cos(3*gamma)+.00148*math.sin(3*gamma)
 h=math.radians((hour*60+eq+4*longitude)/4-180);lat=math.radians(latitude)
 east=-math.cos(dec)*math.sin(h);north=math.cos(lat)*math.sin(dec)-math.sin(lat)*math.cos(dec)*math.cos(h);up=math.sin(lat)*math.sin(dec)+math.cos(lat)*math.cos(dec)*math.cos(h)
 return dict(elevation_deg=math.degrees(math.asin(max(-1,min(1,up)))),azimuth_deg=(math.degrees(math.atan2(east,north))+360)%360,scope='approximate geometric solar position')
if __name__=='__main__':
 u=datetime.timezone.utc
 a=position(datetime.datetime(2026,3,20,12,tzinfo=u),0,0);b=position(datetime.datetime(2026,3,20,0,tzinfo=u),0,0)
 assert a['elevation_deg']>85 and b['elevation_deg']<-85
 print(a,b)
