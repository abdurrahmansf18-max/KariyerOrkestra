import "./style.css"
import Menu from "./menu"
export const metadata={title:"Kariyer Orkestra",description:"Aday çalışma alanı"}
export const viewport={width:"device-width",initialScale:1}
const themeInit=`try{var t=localStorage.getItem("ko_theme");document.documentElement.dataset.theme=t==="light"?"light":"dark"}catch{}`
export default function Root({children}:{children:React.ReactNode}){
  return <html lang="tr" data-theme="dark" suppressHydrationWarning>
    <head><script dangerouslySetInnerHTML={{__html:themeInit}}/></head>
    <body><Menu/><main>{children}</main></body>
  </html>
}
