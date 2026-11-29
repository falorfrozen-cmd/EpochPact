#include "../core/craft_rules.hpp"
#include <cstdio>
#include <stdexcept>
#include <string>
int main() {
    using namespace ep::crafting::rules;
    unsigned failures=0;
    const auto check=[&](bool ok,const char* name){if(!ok)++failures;std::printf("%s %s\n",ok?"ok":"FAIL",name);};
    const auto refused=[&](const char* input,const char* name){
        try{(void)ParseAffixes(input);check(false,name);}catch(const std::runtime_error&){check(true,name);}
    };
    check(ParseAffixes("keep").empty(),"keep adds no affixes");
    {
        const auto old=ParseAffixes("12,345");
        check(old.size()==2 && old[0].id==12 && old[0].tier==7 && old[0].roll==kItemRoll && old[1].id==345,"plain IDs keep T7 and the item-wide roll");
    }
    {
        const auto chosen=ParseAffixes("12:1:1,345:5:50,6:8:100,7:7:r");
        check(chosen.size()==4,"four chosen affixes");
        check(chosen[0].tier==1 && chosen[0].roll==1,"T1 at 1%");
        check(chosen[1].tier==5 && chosen[1].roll==50,"T5 at 50%");
        check(chosen[2].tier==8 && chosen[2].roll==100,"T8 at 100%");
        check(chosen[3].tier==7 && chosen[3].roll==kRandomRoll,"random roll");
    }
    check(ParseAffixes("1,2,3,4,5,6,7").size()==7,"seven affixes");
    {
        const auto tiers=ParseTiers("12:8,345:1");
        check(tiers.size()==2 && tiers[0].id==12 && tiers[0].tier==8 && tiers[1].id==345 && tiers[1].tier==1,"tier changes");
        bool threw=false;
        for(const char* bad:{"","none","12","12:0","12:9","12:8,12:7","x:3","12:3:101","12:3:x","12:3:","12:3:-1"}){
            try{ParseTiers(bad);}catch(const std::runtime_error&){threw=true;continue;}
            threw=false;break;
        }
        check(threw,"bad tier changes are refused");
        const auto values=ParseTiers("12:3:50,345:8:0,7:5:100");
        check(values.size()==3 && values[0].tier==3 && values[0].roll==50 && values[1].roll==0 && values[2].roll==100,"tier and value changes");
        check(tiers[0].roll==-1 && tiers[1].roll==-1,"a tier change alone keeps the value");
        check(ValueByte(0)==0 && ValueByte(100)==255 && ValueByte(50)==128,"values as roll bytes");
        check(ValuePercent(0)==0 && ValuePercent(255)==100 && ValuePercent(128)==50 && ValuePercent(ValueByte(37))==37,"roll bytes as values");
    }
    check(ParseAffixes("1,2,3,4,5,6,7,8,9,10,11,12").size()==12,"twelve affixes");
    refused("1,2,3,4,5,6,7,8,9,10,11,12,13","thirteen affixes are refused");
    refused("4,4","the same affix twice is refused");
    refused("4:3:10,4:5:10","the same affix with two tiers is refused");
    check(ParseAffixes("1:8:100,2:8:r,3:8:50,4:8:1,5:8:100,6:8:100,7:8:100").size()==7,"seven T8 affixes");
    refused("1:0:50","tier 0 is refused");
    refused("1:9:50","tier 9 is refused");
    refused("1:7:0","roll 0% is refused");
    refused("1:7:101","roll 101% is refused");
    refused("1:7","a tier without a roll is refused");
    refused("1:7:x","a roll that is not a number or r is refused");
    refused("","an empty selection is refused");
    refused("1,,2","an empty token is refused");
    refused("65536","IDs above the game's range are refused");
    refused("-1","negative IDs are refused");
    check(RollByte(100,false,7)==255 && RollByte(50,true,7)==128 && RollByte(1,true,7)==3,"percent to roll byte");
    check(RollByte(kItemRoll,true,7)==255 && RollByte(kItemRoll,false,7)==128,"item-wide maximum and midpoint");
    check(RollByte(kRandomRoll,true,201)==201,"random roll is used as given");
    bool threw=false;try{(void)RollByte(101,true,1);}catch(const std::runtime_error&){threw=true;}
    check(threw,"invalid percent is refused");
    std::printf("%u failures\n",failures);
    return failures?1:0;
}
