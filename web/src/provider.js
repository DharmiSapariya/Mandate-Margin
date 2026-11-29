// Shared runtime display constants. Monetary chart inputs are in INR.
export const END = new Date().setUTCHours(24,0,0,0);
export const DAY = 86400000;
export const actions=['ALLOW','STEP-UP','HOLD','BLOCK'];
export const actors=['Human','Scripted bot','LLM agent'];
export const costs=(a,p)=>[p*a,(1-p)*20+p*.3*a,(1-p)*150+p*.1*a,(1-p)*500];
