import "./style.css"
import Menu from "./menu"
export const metadata={title:"Kariyer Orkestra",description:"Aday çalışma alanı"}
export const viewport={width:"device-width",initialScale:1}
export default function Root({children}:{children:React.ReactNode}){
  return <html lang="tr"><body><Menu/><main>{children}</main></body></html>
}
