"use client";
import { useEffect, useState } from "react";

type Installer = Event & {prompt:()=>Promise<void>};

export function LocalApp() {
  const [offer,setOffer]=useState<Installer>();
  useEffect(()=>{
    if(!("serviceWorker" in navigator)||!["localhost","127.0.0.1"].includes(location.hostname))return;
    const capture=(e:Event)=>{e.preventDefault();setOffer(e as Installer)};
    const installed=()=>setOffer(undefined);
    window.addEventListener("beforeinstallprompt",capture);
    window.addEventListener("appinstalled",installed);
    void navigator.serviceWorker.register("/sw.js",{updateViaCache:"none"}).catch(()=>{});
    return ()=>{
      window.removeEventListener("beforeinstallprompt",capture);
      window.removeEventListener("appinstalled",installed);
    };
  },[]);
  return offer?<button type="button" onClick={()=>{void offer.prompt();setOffer(undefined)}}>Install JobFinder</button>:null;
}
