// SPDX-License-Identifier: Apache-2.0
import React, {useEffect, useState} from 'react';
import {Linking, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View} from 'react-native';
import {SafeAreaProvider, SafeAreaView} from 'react-native-safe-area-context';
const {createDiscovery, scopes, categories} = require('./discovery.cjs');

// No service, telemetry, applicant profile or government API is reachable from this screen.
export const discovery = createDiscovery(undefined, url => Linking.openURL(url));

const copy = {
  en: {
    lang: 'Français', switch: 'Switch to French', mark: 'CIVITAS FUNDING', pilot: 'RESEARCH PREVIEW',
    title: 'Find a starting point for funding',
    intro: 'Explore government sources for student aid, scholarships and business support.',
    notice: 'Independent project by RegenExcalibur. No government affiliation or endorsement.',
    search: 'Search funding sources', example: 'Try “scholarships” or “Edmonton”',
    privacy: 'Search stays on this screen. No account or personal information needed.',
    audience: 'What are you looking for?', jurisdiction: 'Level of government', all: 'All',
    education: 'Students', business: 'Businesses', federal: 'Federal', provincial: 'Provincial',
    municipal: 'Municipal', territorial: 'Territorial', results: 'Sources',
    empty: 'No matching sources. Try a shorter search or clear the filters.',
    reset: 'Clear filters', tag: 'OFFICIAL SOURCE LINK',
    limitations: 'This preview does not verify which opportunities are open or decide whether you qualify.',
    external: 'Open official source', enOnly: 'Linked source in English', reviewed: 'Link last checked',
    failed: 'Couldn’t open the source. Try again when you’re online.', footer: 'Built by RegenExcalibur  ·  Justice Gray Maciocha (1JGM)',
  },
  fr: {
    lang: 'English', switch: 'Passer à l’anglais', mark: 'FINANCEMENT CIVITAS', pilot: 'APERÇU DE RECHERCHE',
    title: 'Trouvez par où commencer',
    intro: 'Explorez des sources gouvernementales sur l’aide aux études, les bourses et le soutien aux entreprises.',
    notice: 'Projet indépendant de RegenExcalibur. Sans affiliation ni approbation gouvernementale.',
    search: 'Rechercher des sources de financement', example: 'Essayez « bourses » ou « Edmonton »',
    privacy: 'La recherche reste sur cet écran. Aucun compte ni renseignement personnel requis.',
    audience: 'Que cherchez-vous?', jurisdiction: 'Ordre de gouvernement', all: 'Tout',
    education: 'Études', business: 'Entreprises', federal: 'Fédéral', provincial: 'Provincial',
    municipal: 'Municipal', territorial: 'Territorial', results: 'Sources',
    empty: 'Aucune source correspondante. Essayez une recherche plus courte ou effacez les filtres.',
    reset: 'Effacer les filtres', tag: 'LIEN VERS UNE SOURCE OFFICIELLE',
    limitations: 'Cet aperçu ne vérifie pas si les possibilités sont ouvertes et ne détermine pas votre admissibilité.',
    external: 'Ouvrir la source officielle', enOnly: 'Source liée en anglais', reviewed: 'Lien vérifié le',
    failed: 'Impossible d’ouvrir la source. Réessayez lorsque vous serez en ligne.', footer: 'Conçu par RegenExcalibur  ·  Justice Gray Maciocha (1JGM)',
  },
};

function Choice({label, selected, change}) {
  return <Pressable accessibilityRole="button" accessibilityState={{selected}} onPress={change}
    style={({focused, pressed}) => [s.choice, selected && s.selected, pressed && s.pressed, focused && s.focus]}>
    <Text style={[s.choiceText, selected && s.selectedText]}>{label}</Text>
  </Pressable>;
}

function FundingScreen({service = discovery}) {
  const [language, setLanguage] = useState('en');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('all');
  const [scope, setScope] = useState('all');
  const [failure, setFailure] = useState('');
  const t = copy[language];
  useEffect(() => {
    if (Platform.OS === 'web' && typeof document !== 'undefined') document.documentElement.lang = language;
  }, [language]);
  const rows = service.find({language, query, category, scope});
  const reset = () => {setQuery(''); setCategory('all'); setScope('all'); setFailure('');};
  return <SafeAreaView style={s.safe}>
    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={s.scroll}>
      <View style={s.container} accessibilityLanguage={language === 'en' ? 'en-CA' : 'fr-CA'}>
        <View style={s.top}>
          <View style={s.brand}><View style={s.dot} /><Text style={s.wordmark}>{t.mark}</Text></View>
          <Pressable accessibilityRole="button" accessibilityLabel={t.switch}
            onPress={() => {setLanguage(language === 'en' ? 'fr' : 'en'); setFailure('');}}
            style={({focused}) => [s.language, focused && s.focus]}>
            <Text style={s.languageText}>{t.lang}</Text>
          </Pressable>
        </View>
        <View style={s.hero}>
          <Text style={s.kicker}>{t.pilot}</Text>
          <Text accessibilityRole="header" style={s.title}>{t.title}</Text>
          <Text style={s.heroBody}>{t.intro}</Text>
          <Text style={s.heroNotice}>{t.notice}</Text>
        </View>
        <View style={s.controls}>
          <Text style={s.label}>{t.search}</Text>
          <TextInput accessibilityLabel={t.search} value={query} onChangeText={setQuery} maxLength={100}
            autoCorrect={false} autoComplete="off" placeholder={t.example} placeholderTextColor="#46586a" style={s.input}/>
          <Text style={s.hint}>{t.privacy}</Text>
          <Text accessibilityRole="header" style={s.label}>{t.audience}</Text>
          <View style={s.options}>{['all', ...categories].map(key =>
            <Choice key={key} label={t[key]} selected={category === key} change={() => setCategory(key)}/>
          )}</View>
          <Text accessibilityRole="header" style={s.label}>{t.jurisdiction}</Text>
          <View style={s.options}>{['all', ...scopes].map(key =>
            <Choice key={key} label={t[key]} selected={scope === key} change={() => setScope(key)}/>
          )}</View>
          <Pressable accessibilityRole="button" onPress={reset}
            style={({focused}) => [s.language, s.reset, focused && s.focus]}>
            <Text style={s.languageText}>{t.reset}</Text>
          </Pressable>
        </View>
        <View style={s.results}>
          <Text accessibilityRole="header" accessibilityLiveRegion="polite" style={s.resultTitle}>{t.results} · {rows.length}</Text>
          <Text style={s.hint}>{t.limitations}</Text>
          {!rows.length && <Text accessibilityLiveRegion="polite" style={s.empty}>{t.empty}</Text>}
          {rows.map(record => {
            const source = service.source(record.id, language);
            return <View key={record.id} style={s.card}>
              <Text style={s.cardLabel}>{t.tag}  ·  {t[record.scope]}</Text>
              <Text accessibilityRole="header" style={s.cardTitle}>{record.label[language]}</Text>
              <Text style={s.hint}>{record.publisher}  ·  {t.reviewed} {record.reviewedOn}</Text>
              {language === 'fr' && source?.language === 'en' && <Text style={s.hint}>{t.enOnly}</Text>}
              <Pressable accessibilityRole="link" accessibilityLabel={t.external + ' : ' + record.label[language]}
                onPress={async () => {setFailure(''); if (!await service.open(record.id, language)) setFailure(record.id);}}
                style={({focused}) => [s.language, s.reset, focused && s.focus]}>
                <Text style={s.languageText}>{t.external} ↗</Text>
              </Pressable>
              {failure === record.id && <Text accessibilityRole="alert" style={s.hint}>{t.failed}</Text>}
            </View>;
          })}
        </View>
        <Text style={s.footer}>{t.footer}</Text>
      </View>
    </ScrollView>
  </SafeAreaView>;
}
export default function App(){
  return <SafeAreaProvider><FundingScreen /></SafeAreaProvider>;
}

const ink = '#192b43', ocean = '#102a43', action = '#184b77', gold = '#f5ca72', paper = '#f4f6fa';
const s = StyleSheet.create({
  safe:{flex:1,backgroundColor:paper},scroll:{alignItems:'center'},
  container:{width:'100%',maxWidth:800,paddingHorizontal:16,paddingBottom:30},
  top:{paddingVertical:8,flexDirection:'row',justifyContent:'space-between',alignItems:'center',gap:8},
  brand:{flex:1,flexDirection:'row',alignItems:'center',gap:8},
  dot:{width:12,height:12,backgroundColor:'#8a2c52',transform:[{rotate:'45deg'}]},
  wordmark:{flexShrink:1,fontWeight:'800',letterSpacing:1,color:ink},
  language:{minHeight:48,justifyContent:'center',alignSelf:'flex-start',paddingHorizontal:8,borderRadius:4},
  languageText:{fontSize:16,color:action,textDecorationLine:'underline',fontWeight:'700'},
  hero:{backgroundColor:ocean,borderRadius:16,padding:22,borderLeftWidth:4,borderLeftColor:gold},
  kicker:{fontSize:13,fontWeight:'800',letterSpacing:1,color:gold},
  title:{fontSize:34,lineHeight:41,color:'#ffffff',fontWeight:'800',marginTop:9},
  heroBody:{fontSize:17,lineHeight:24,color:'#ffffff',marginTop:8},
  heroNotice:{color:'#edf1f8',lineHeight:20,marginTop:14},
  controls:{paddingTop:18,gap:9},
  label:{fontSize:16,fontWeight:'800',color:ink},
  input:{width:'100%',minHeight:48,backgroundColor:'#ffffff',padding:12,borderWidth:1,
    borderColor:'#61758a',borderRadius:8,color:ink,fontSize:16},
  hint:{fontSize:14,lineHeight:20,color:'#374b61'},
  options:{flexDirection:'row',flexWrap:'wrap',gap:7},
  choice:{minHeight:48,paddingHorizontal:12,paddingVertical:8,justifyContent:'center',
    maxWidth:'100%',borderRadius:9,borderWidth:1,borderColor:'#61758a',backgroundColor:'#fff'},
  choiceText:{color:ink,fontSize:15,fontWeight:'600'},
  selected:{backgroundColor:action,borderColor:action},selectedText:{color:'#fff'},
  pressed:{opacity:.85},focus:{borderColor:'#8a2c52',borderWidth:3},
  reset:{paddingHorizontal:0},
  results:{gap:10},resultTitle:{fontSize:24,fontWeight:'800',color:ink},
  card:{padding:16,backgroundColor:'#fff',borderRadius:12,borderWidth:1,borderColor:'#b4c2d0',gap:5},
  cardLabel:{fontSize:12,color:'#54314d',fontWeight:'800'},
  cardTitle:{fontSize:21,fontWeight:'800',color:ink},
  empty:{paddingVertical:15,color:ink},footer:{fontSize:14,color:ink,marginTop:25},
});
