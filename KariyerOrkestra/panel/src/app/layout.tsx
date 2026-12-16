import "./style.css"
import Menu from "./menu"
export const metadata={title:"Kariyer Orkestra",description:"Aday çalışma alanı"}
export default function Root({children}:{children:React.ReactNode}){
  return <html lang="tr"><body><Menu/><main>{children}</main></body></html>
}
