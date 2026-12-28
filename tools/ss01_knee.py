# Used for the SOFT SYSTEMS hero (b174): roll off highlights after Cycles so the brand orange is not clipped.
"""Roll off highlights above a knee (display space, per channel) after rendering under-exposed by GAIN stops. usage: knee.py IN16.png OUT.png GAIN_STOPS [KNEE]"""
import sys,cv2,numpy as np
x=cv2.imread(sys.argv[1],cv2.IMREAD_UNCHANGED)[...,:3].astype(np.float64)/65535
g=2**float(sys.argv[3]);k=float(sys.argv[4]) if len(sys.argv)>4 else .78
# gain in linear light, then back to display
lin=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)*g
d=np.where(lin<=.0031308,lin*12.92,1.055*np.clip(lin,0,None)**(1/2.4)-.055)
y=np.where(d<k,d,k+(1-k)*(1-np.exp(-(d-k)/(1-k))))
cv2.imwrite(sys.argv[2],np.clip(np.round(y*65535),0,65535).astype(np.uint16))
