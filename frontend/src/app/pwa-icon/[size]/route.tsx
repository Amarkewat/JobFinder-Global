import { ImageResponse } from "next/og";

export async function GET(_request: Request, {params}:{params:Promise<{size:string}>}) {
  const {size}=await params;
  if (size!=="192" && size!=="512") return new Response(null,{status:404});
  const width=Number(size);
  return new ImageResponse(
    <div style={{display:"flex",width:"100%",height:"100%",background:"#f35421",alignItems:"center",justifyContent:"center"}}>
      <svg width={width*.68} height={width*.68} viewBox="0 0 60 60" fill="none" stroke="white" strokeWidth="4">
        <rect x="5" y="16" width="50" height="34" rx="7"/>
        <path d="M21 16V9h18v7M5 30q25 9 50 0M30 30v9"/>
      </svg>
    </div>, {width,height:width,headers:{"Cache-Control":"public, max-age=86400"}}
  );
}
