package main

import "fmt"

func main() {
	var arr [20]int
	var max1, max2, a, b int

	for i := 0; i < 20; i++ {
		fmt.Scan(&arr)
	}
	max1, max2 = arr[0], arr[0]

	for i := 1; i < 20; i++ {
		if arr[i] >= max1 || arr[i] >= max2 {
			if arr[i] >= max1 {
				max2 = max1
				max1 = arr[i]
				a = i
			} else if arr[i] >= max2 {
				max2 = arr[i]
				b = i
			}
		}
	}
	if a > b {
		fmt.Println(max1, max2)
	} else {
		fmt.Println(max2, max1)
	}

}
