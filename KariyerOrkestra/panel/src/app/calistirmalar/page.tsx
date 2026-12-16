"use client"
import {useEffect,useState} from "react"
import Link from "next/link"
import {Title,api,Data,Badge,jobs,Empty,useAction,time} from "../ui"
export default function Runs(){
 const [rows,set]=useState<Data[]>([])
 const {run,notice}=useAction()
 useEffect(()=>{run(async()=>set(await api("calistirmalar")))},[])
 return <><Title title="Çalıştırmalar" sub="Bir işlemin adımlarını ve karar gerekçelerini görüntüleyin."/>{notice}<section>{!rows.length&&<Empty>Henüz çalıştırma yok.</Empty>}
 {rows.map(x=><Link className="entry row spread" key={x.id} href={"/canli?id="+x.id}><div><h3>{jobs[x.tur]}</h3><p>{x.id} · {time(x.zaman)}</p></div><Badge value={x.durum}/></Link>)}</section></>
}
