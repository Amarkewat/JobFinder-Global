import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name:"JobFinder Global",
    short_name:"JobFinder",
    description:"Explore reviewed jobs, save applications and prepare your resume on this device.",
    id:"/", scope:"/", start_url:"/", display:"standalone", background_color:"#f7f9fc", theme_color:"#17253b",
    icons:[192,512].map(size=>({src:"/pwa-icon/"+size,sizes:size+"x"+size,type:"image/png",purpose:"any"})),
    shortcuts:[{name:"Government jobs",url:"/government-jobs?country=IN"},{name:"My career",url:"/account"}],
  };
}
