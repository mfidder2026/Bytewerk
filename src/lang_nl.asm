// =====================================================================
//  BYTEWERK - the Dutch texts (tools/build.py --lang nl: -define NL).
//  The same labels and widths as src/lang_en.asm. The instructions have
//  Dutch names and keys here; tools/lang.py has the same keys for the tests.
//  STEPS is TIKKEN (ticks): STAP is the instruction MOVE.
// =====================================================================
.label PROGLET = 10             // "PROGRAMMA A": where the robot's letter goes
.var WS_NAME = "DE WERKPLAATS"  // the workshop room's name (the top border)

txtSaving:  .text "OPSLAAN ...     "
opNames:    .text "STAP   LINKS  RECHTS GRIJP  ZET    ALS ZIEALS HEBGA NAARPLUS   MIN    ALS NULWACHT  DOE    TERUG  "
opLen:      .byte 0, 4, 5, 6, 5, 3, 7, 7, 7, 4, 3, 7, 5, 3, 5
thingNames: .text "LEEG MUUR KRAT ROOD BLAUWLIFT ROBOT"
.var km = Hashtable()
.eval km.put(13, 1)             // S STAP (MOVE)
.eval km.put(42, 2)             // L LINKS (TURN L)
.eval km.put(17, 3)             // R RECHTS (TURN R)
.eval km.put(26, 4)             // G GRIJP (GRAB)
.eval km.put(12, 5)             // Z ZET (DROP)
.eval km.put(33, 6)             // I ALS ZIE (IF SEE)
.eval km.put(29, 7)             // H ALS HEB (IF HOLD)
.eval km.put(10, 8)             // A GA NAAR (JUMP)
.eval km.put(30, 9)             // U PLUS (ADD)
.eval km.put(36, 10)            // M MIN (SUB)
.eval km.put(35, 11)            // 0 ALS NUL (IF ZERO)
.eval km.put(9, 12)             // W WACHT (WAIT)
.eval km.put(18, 13)            // D DOE (CALL)
.eval km.put(22, 14)            // T TERUG (BACK)
txtProg:    .text "PROGRAMMA       "
txtHead:    .text "      NU   PAR  "
txtLines:   .text "REGELS"
txtSteps:   .text "TIKKEN"
txtPuzzle:  .text "PUZZEL    VAN 36"
txtBest:    .text "BESTE"
medalText:  .text "  -   BRONS ZILVERGOUD  "
txtHelp:    .text "F1 GA F3 SNEL F5 STAP F7 STOP N P PUZZEL"
modeText:   .text "BEWERKEN        "
            .text "DRAAIT          "
            .text "DRAAIT SNEL     "
            .text "STAP VOOR STAP  "
            .text "OPGELOST!       "
            .text "NIET OPGELOST   "
            .text "TE VEEL TIKKEN  "
// the band's texts per mode (modeIdx)
bandEdit0:  .text "SCHRIJF EEN PROGRAMMA:  S STAP  L LINKS  R RECHTS  G GRIJP  Z ZET  -  "
            .text "DEL WIST  CRSR OP EN NEER DE REGEL  SHIFT CLR EEN NIEUW PROGRAMMA  -  F1 START  -  "
            .text "OOK MET EEN JOYSTICK IN POORT 2  -  VAST? ? GEEFT EEN TIP  -  "
            .byte 0
bandEdit1:  .text "NIEUW: A GA NAAR GAAT VERDER OP EEN ANDERE REGEL, + EN - KIEZEN HEM  -  "
            .text "EEN LUS DOET HETZELFDE WERK NOG EENS  -  S STAP  L LINKS  R RECHTS  G GRIJP  Z ZET  DEL WIST  -  "
            .byte 0
bandEdit2:  .text "NIEUW: I ALS ZIE EN H ALS HEB: IS HET NIET WAAR, DAN SLAAT DE ROBOT DE VOLGENDE REGEL OVER  -  "
            .text "+ EN - KIEZEN WAT  -  S STAP  L R DRAAI  G GRIJP  Z ZET  A GA NAAR  -  "
            .byte 0
bandEdit3:  .text "DE SENSOREN ZIJN UIT IN DEZE ZAAL: TEL!  U PLUS  M MIN  0 ALS NUL SLAAT DE VOLGENDE REGEL OVER "
            .text "ALS DE TELLER NIET 0 IS  -  S STAP  L R DRAAI  G GRIJP  Z ZET  A GA NAAR  -  "
            .byte 0
bandEdit4:  .text "TWEE ROBOTS, TWEE PROGRAMMA'S: CRSR RECHTS WISSELT  -  OM DE BEURT, ELK EEN REGEL  -  "
            .text "W WACHT DOET NIETS  -  ? EEN TIP  -  "
            .byte 0
bandEdit5:  .text "NIEUW: D DOE GAAT VERDER OP EEN REGEL, EN T TERUG GAAT VERDER NA DE REGEL MET DOE  -  "
            .text "SCHRIJF EEN STUK EEN KEER, DOE HET ZO VAAK ALS JE WILT  -  + EN - KIEZEN DE REGEL  -  "
            .text "ELKE INSTRUCTIE WERKT HIER  -  ? EEN TIP  -  "
            .byte 0
bandRun:    .text "DE ROBOT VOERT JE PROGRAMMA UIT  -  F5 STAP  F7 STOP  -  "
            .byte 0
bandStep:   .text "F5 DE VOLGENDE STAP  -  F1 START  F3 SNEL  F7 STOP  -  "
            .byte 0
bandSolved: .text "OPGELOST!  DE MACHINE ZOEMT  -  N DE VOLGENDE PUZZEL  F7 TERUG NAAR HET PROGRAMMA  -  "
            .byte 0
bandBronze: .text "OPGELOST!  EEN BRONZEN MEDAILLE  -  BINNEN PAR REGELS EN PAR TIKKEN GEEFT GOUD  -  "
            .text "N DE VOLGENDE PUZZEL  F7 TERUG NAAR HET PROGRAMMA  -  "
            .byte 0
bandSilver: .text "OPGELOST!  EEN ZILVEREN MEDAILLE  -  NOG EEN PAR EN HET IS GOUD  -  "
            .text "N DE VOLGENDE PUZZEL  F7 TERUG NAAR HET PROGRAMMA  -  "
            .byte 0
bandGold:   .text "OPGELOST!  GOUD!  DE MACHINE ZOEMT  -  N DE VOLGENDE PUZZEL  F7 TERUG NAAR HET PROGRAMMA  -  "
            .byte 0
bandFailed: .text "HET PROGRAMMA IS KLAAR MAAR DE OPDRACHT NIET  -  F7 TERUG NAAR HET PROGRAMMA  -  ? OF STICK OMHOOG: EEN TIP  -  "
            .byte 0
bandLong:   .text "TE VEEL TIKKEN: LOOPT DE ROBOT IN EEN KRINGETJE?  -  F7 TERUG NAAR HET PROGRAMMA  -  ? OF STICK OMHOOG: EEN TIP  -  "
            .byte 0
bandDemo:   .text "DEMO  -  EEN PROGRAMMA BESPEELT DE MACHINE  -  DRUK OP EEN TOETS  -  "
            .byte 0
txtZone:    .text "ZONE  "
txtSpace:   .text "SPATIE: DE ZAAL IN"
txtSub:     .text "PROGRAMMEER DE MACHINE, PER ZAAL  "
txtKeys:    .text "F1 SPELEN   F3 UITLEG   F5 WERKPLAATS "
txtTitleName: .text "BYTEWERK                "
txtHelpName: .text "ZO SPEEL JE             "
txtEndName: .text "DE MACHINE LEEFT        "
bandCard:   .text "SPATIE: DE ZAAL IN  -  RUN/STOP: DE TITEL  -  "
            .byte 0
bandTitle:  .text "BYTEWERK  -  DE MACHINE HEEFT PROGRAMMA'S NODIG, EN ELKE REGEL DIE JE SCHRIJFT IS EEN NOOT "
            .text "IN ZIJN MUZIEK  -  F1 SPELEN  F3 UITLEG  F5 DE WERKPLAATS: BOUW JE EIGEN ZAAL  -  "
            .text "VUUR OP DE JOYSTICK: SPELEN  -  "
            .byte 0
bandHelp:   .text "SPATIE: DE VOLGENDE BLADZIJDE  -  RUN/STOP: DE TITEL  -  "
            .byte 0
bandEnd:    .text "ALLE 36 ZALEN DRAAIEN  -  DE MACHINE SPEELT ZIJN SYMFONIE, EN JOUW PROGRAMMA'S ZIJN DE "
            .text "MELODIEEN  -  SPATIE: DE TITEL  -  "
            .byte 0
wsTask1: .text "ZET DE RODE KRATTEN OP DE LIFTEN        "
wsTask2: .text "ZET DE BLAUWE KRATTEN OP DE LIFTEN      "
wsTask3: .text "ZET ELK KRAT OP EEN LIFT                "
txtWsKeys:
        .text "DE WERKPLAATS   "
        .text "                "
        .text "CRSR   HET VAK  "
        .text "W MUUR  L LIFT  "
        .text "R ROOD  B BLAUW "
        .text "SPATIE VLOER    "
        .text "1 ROBOT A       "
        .text "2 ROBOT B       "
        .text "  NOG EENS: HIJ "
        .text "  DRAAIT RECHTS "
        .text "G HET DOEL      "
        .text "C DE ZAALCODE   "
        .text "F1 PROGRAMMEER  "
        .text "   EN TEST      "
        .text "N P IN DE ZAAL: "
        .text "   WEER BOUWEN  "
        .text "STOP DE TITEL   "
txtWsHead: .text "DE WERKPLAATS   "
bandWs: .text "DE WERKPLAATS: BOUW EEN EIGEN ZAAL, SCHRIJF DAN ZIJN PROGRAMMA  -  CRSR BEWEEGT, "
        .text "SHIFT CRSR GAAT TERUG  -  G: WELKE KRATTEN OP EEN LIFT MOETEN  -  "
        .text "DE ZAAL WORDT MET JE MEDAILLES OP DE DISK BEWAARD  -  "
        .byte 0
bandCode: .text "DE ZAALCODE: SCHRIJF HEM OP, OF GEEF HEM AAN EEN VRIEND  -  TYP DE CODE VAN EEN ANDERE ZAAL EN "
        .text "DRUK OP RETURN: DIE KOMT IN DE PLAATS VAN DEZE  -  DEL WIST  -  RUN/STOP TERUG  -  "
        .byte 0
bandCodeBad: .text "DIE CODE KLOPT NIET: KIJK NOG EENS NAAR ELKE LETTER  -  RUN/STOP TERUG  -  "
        .byte 0
txtCodeName: .text "DE ZAALCODE             "
txtCodeThis: .text "DEZE ZAAL:  "
txtCodeType: .text "TYP EEN CODE"
bandWsNo: .text "NOG NIET: ER STAAT GEEN KRAT VAN DE GOEDE SOORT NAAST DE LIFTEN  -  DRUK OP G OF ZET ER EEN NEER  -  "
        .byte 0
