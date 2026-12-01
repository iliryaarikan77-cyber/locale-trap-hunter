package misc

import (
	"sort"
	"strings"
)

func Heading(s string) string { return strings.Title(s) } // GO-TITLE
func Names(xs []string)       { sort.Strings(xs) }        // GO-SORT-STRINGS (low)
