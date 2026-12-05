#include <stdint.h>
#include <stddef.h>
/* C11 literals and target character widths, not host wchar_t assumptions. */
_Static_assert(sizeof('A')==2 && sizeof(L'\u03a9')==2,"characters");
_Static_assert(sizeof(u"x")==4 && sizeof(U"x")==8,"UTF literal widths");
_Static_assert(sizeof(u"\U0001f600")==6,"UTF16 surrogate pair");
_Static_assert(sizeof(u8"\u00e9")==3,"UTF8 execution string");
_Static_assert(_Generic(u'x',uint_least16_t:1,default:0),"C11 char16 type compatibility");
_Static_assert(_Generic(U'x',uint_least32_t:1,default:0),"C11 char32 type compatibility");
const uint_least16_t wide_text[]=u"\u03a9";
const uint32_t universal_text[]=U"\U0001f600";
const char *joined="ab" "cd\x45";
float hex_float=0x1.8p+1f;
uint32_t octal_hex=0777UL+0x12340000UL;
int digraph_array<:3:> = <% 1,2,3 %>;
int lexical(void){return joined[4]+digraph_array[1]+(wide_text[0]==0x3a9);}
