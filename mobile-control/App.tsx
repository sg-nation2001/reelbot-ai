import React, { useEffect, useState } from "react";
import { SafeAreaView, ScrollView, Text, TextInput, Pressable, View, ActivityIndicator } from "react-native";
import { StatusBar } from "expo-status-bar";
const ORANGE = "#f07824";
export default function App() {
 const [base,setBase]=useState("http://192.168.1.10:8001");
 const [health,setHealth]=useState<any>(null); const [queue,setQueue]=useState<any[]>([]);
 const [busy,setBusy]=useState(false); const [error,setError]=useState("");
 async function refresh(){setBusy(true);setError("");try{
  const root=base.trim().replace(/\/$/,"");
  const [h,q]=await Promise.all([fetch(root+"/health"),fetch(root+"/review/queue?status=pending&limit=20")]);
  if(!h.ok||!q.ok)throw new Error("API returned an error. Check the address and server.");
  setHealth(await h.json());setQueue((await q.json()).items||[]);
 }catch(e:any){setError(e.message||"Could not connect");}finally{setBusy(false);}}
 useEffect(()=>{refresh();},[]);
 return <SafeAreaView style={{flex:1,backgroundColor:"#101114"}}><StatusBar style="light"/><ScrollView contentContainerStyle={{padding:22,gap:16}}>
  <Text style={{color:"white",fontSize:28,fontWeight:"800"}}>REELBOT <Text style={{color:ORANGE}}>CONTROL</Text></Text>
  <Text style={{color:"#b9bac2"}}>Local review companion · approval-gated workflow</Text>
  <View style={{backgroundColor:"#1b1c22",padding:16,borderRadius:14,gap:10}}>
   <Text style={{color:"white",fontWeight:"700"}}>API server address</Text>
   <TextInput value={base} onChangeText={setBase} autoCapitalize="none" placeholder="http://PC-LAN-IP:8001" placeholderTextColor="#888" style={{color:"white",borderWidth:1,borderColor:"#444",borderRadius:8,padding:10}}/>
   <Pressable onPress={refresh} style={{backgroundColor:ORANGE,padding:12,borderRadius:9,alignItems:"center"}}><Text style={{fontWeight:"800",color:"#111"}}>CONNECT / REFRESH</Text></Pressable>
  </View>
  {busy&&<ActivityIndicator color={ORANGE}/ >}{error?<Text style={{color:"#ff9b86"}}>{error}</Text>:null}
  <View style={{backgroundColor:"#1b1c22",padding:16,borderRadius:14,gap:6}}>
   <Text style={{color:"white",fontSize:18,fontWeight:"700"}}>Server status</Text><Text style={{color:health?.status==="ok"?"#9fe2ad":"#ffcc80"}}>{health?.status||"Not connected"}</Text>
   <Text style={{color:"#b9bac2"}}>Categories: {health?.categories?.length??"—"}</Text><Text style={{color:"#b9bac2"}}>Pending reviews: {queue.length}</Text>
  </View>
  <Text style={{color:"white",fontSize:18,fontWeight:"700"}}>Pending review queue</Text>
  {queue.map(item=><View key={item.id} style={{backgroundColor:"#1b1c22",padding:14,borderRadius:12}}>
   <Text style={{color:"white",fontWeight:"700"}}>{item.title}</Text><Text style={{color:"#b9bac2",marginTop:5}}>{item.category} · {item.license_name||"Licence not listed"}</Text>
   <Text style={{color:"#ffcc80",marginTop:5}}>Review on the desktop dashboard before approval.</Text>
  </View>)}
  <Text style={{color:"#777",fontSize:12}}>Use only on a trusted network. This starter does not expose an internet-facing API or publish videos.</Text>
 </ScrollView></SafeAreaView>;
}
