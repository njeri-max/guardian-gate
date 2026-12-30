import { createContext, useContext } from "react";

const en = {
  login: "Log in",
  logout: "Log out",
  email: "Email",
  password: "Password",
  promise: "Every child goes home with the right person.",
  myChildren: "My children",
  whoCollects: "Who is collecting {name}?",
  day: "Day",
  allow: "Allow",
  addAdult: "Add someone you trust",
  adultName: "Their name",
  relationship: "Relationship",
  add: "Add",
  noAdults: "Add an adult you trust, then choose the day.",
  shareInvite: "Send this private link to {name}. It works once.",
  copy: "Copy link",
  copied: "Copied",
  allowed: "Allowed pickups",
  none: "Nothing yet.",
  cancel: "Cancel",
  collectMyself: "I am collecting {name}",
  collecting: "Children you are collecting today",
  openPass: "Open pass for {name}",
  passFor: "Your pass for {name}",
  showStaff: "Show this to staff. They will also check your face.",
  newCode: "New code in {seconds} seconds",
  close: "Close",
  news: "News",
  released: "{name} has gone home safely.",
  welcome: "Welcome to GuardianGate",
  choosePassword: "Choose a password with at least 12 characters.",
  join: "Create my account",
  joined: "Your account is ready. Please log in.",
};
export type Word = keyof typeof en;

// Draft Kiswahili: to be checked by a fluent speaker before real use.
const sw: Record<Word, string> = {
  login: "Ingia",
  logout: "Ondoka",
  email: "Barua pepe",
  password: "Nenosiri",
  promise: "Kila mtoto arudi nyumbani na mtu sahihi.",
  myChildren: "Watoto wangu",
  whoCollects: "Nani atamchukua {name}?",
  day: "Siku",
  allow: "Ruhusu",
  addAdult: "Ongeza mtu unayemwamini",
  adultName: "Jina lake",
  relationship: "Uhusiano",
  add: "Ongeza",
  noAdults: "Ongeza mtu mzima unayemwamini, kisha uchague siku.",
  shareInvite: "Mtumie {name} kiungo hiki cha siri. Kinafanya kazi mara moja.",
  copy: "Nakili kiungo",
  copied: "Imenakiliwa",
  allowed: "Ruhusa za kuchukua",
  none: "Hakuna bado.",
  cancel: "Futa ruhusa",
  collectMyself: "Ninamchukua {name} mwenyewe",
  collecting: "Watoto unaowachukua leo",
  openPass: "Fungua pasi ya {name}",
  passFor: "Pasi yako ya {name}",
  showStaff: "Waonyeshe wafanyakazi. Pia wataangalia uso wako.",
  newCode: "Msimbo mpya baada ya sekunde {seconds}",
  close: "Funga",
  news: "Habari",
  released: "{name} ameondoka shuleni salama.",
  welcome: "Karibu GuardianGate",
  choosePassword: "Chagua nenosiri lenye herufi 12 au zaidi.",
  join: "Fungua akaunti yangu",
  joined: "Akaunti yako iko tayari. Tafadhali ingia.",
};

export type Language = "en" | "sw";
export const LanguageContext = createContext<Language>("en");

export function useWords() {
  const language = useContext(LanguageContext);
  return (word: Word, values: Record<string, string | number> = {}) =>
    (language === "sw" ? sw : en)[word].replace(/\{(\w+)\}/g, (_, key) => String(values[key]));
}
